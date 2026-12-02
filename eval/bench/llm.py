"""
LLM clients for the comparable benchmark (eval/bench). Offline evaluation only: Recallic itself never calls an LLM.

  Gemini   answer writer for every system row (one model for all rows). Model: gemini-3.5-flash-lite by default.
           Key: GEMINI_API_KEY from the environment or .env (never printed). Free tier first; the free tier may use
           requests to improve Google's products, so only public benchmark data is ever sent.
  Groq     grader (a different model family from the answer writer): openai/gpt-oss-120b on GROQ_API_KEY.

Both retry on rate limits with backoff and keep a small on-disk cache, so an interrupted run resumes without paying
or waiting for the same request twice.
"""
import hashlib
import json
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / ".phase6_data" / "bench_cache"


def _env(name):
    if os.environ.get(name):
        return os.environ[name]
    p = ROOT / ".env"
    for line in p.read_text().splitlines() if p.exists() else []:
        if line.strip().startswith(name + "="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit(f"{name} is not set")


def _cached(kind, payload, call):
    CACHE.mkdir(parents=True, exist_ok=True)
    key = hashlib.sha256(json.dumps([kind, payload], sort_keys=True).encode()).hexdigest()
    f = CACHE / f"{key}.json"
    if f.exists():
        return json.loads(f.read_text())
    out = call()
    if out is not None:
        f.write_text(json.dumps(out))
    return out


class DailyLimit(RuntimeError):
    """A free tier's daily request or token limit is used up; retrying today is pointless."""


def _post(url, body, headers, tries=8):
    data = json.dumps(body).encode()
    for attempt in range(tries):
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json",
                                                              "User-Agent": "recallic-eval", **headers})
        try:
            # 90 s: a stalled HTTPS read (seen with Gemini on 2 Dec) fails and retries instead of blocking a run for long
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")[:4000]
            if e.code == 429 and ("PerDay" in detail or "(TPD)" in detail or "(RPD)" in detail):
                quota = re.findall(r'"quotaId":\s*"([^"]+)"', detail) or ["daily limit"]
                raise DailyLimit(f"{url.split('/')[2]}: {quota[0]}")
            if e.code in (429, 500, 502, 503, 504):
                # wait what the service asks for (Retry-After header or "try again in 7.5s"), else back off
                hint = e.headers.get("retry-after") if e.headers else None
                m = re.search(r"try again in (?:(\d+)m)?([\d.]+)s", detail)
                if m:
                    hint = (int(m.group(1) or 0) * 60) + float(m.group(2))
                m = re.search(r'"retryDelay":\s*"(\d+)s"', detail)  # Gemini
                if m:
                    hint = float(m.group(1))
                try:
                    wait = min(120.0, float(hint) + 1.0) if hint is not None else min(120, 5 * 2 ** attempt)
                except ValueError:
                    wait = min(120, 5 * 2 ** attempt)
                kind = re.search(r"\(([A-Z]{3})\): Limit (\d+), Used (\d+)", detail)
                print(f"  {e.code}; waiting {wait}s" + (f" [{kind.group(1)} limit {kind.group(2)}, used {kind.group(3)}]" if kind else f" ({detail[:120]!r})"), flush=True)
                time.sleep(wait)
                continue
            raise RuntimeError(f"HTTP {e.code}: {detail}")
        except (urllib.error.URLError, TimeoutError) as e:
            time.sleep(min(60, 5 * 2 ** attempt))
            last = e
    raise RuntimeError("gave up after retries")


GEMINI_MODEL = os.environ.get("BENCH_GEMINI_MODEL", "gemini-3.5-flash-lite")


def gemini(system, user, max_tokens=200, model=GEMINI_MODEL):
    """(text, usage) from Gemini; temperature 0."""
    payload = {"model": model, "system": system, "user": user, "max_tokens": max_tokens}

    def call():
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        body = {"systemInstruction": {"parts": [{"text": system}]},
                "contents": [{"role": "user", "parts": [{"text": user}]}],
                "generationConfig": {"temperature": 0, "maxOutputTokens": max_tokens}}
        out = _post(url, body, {"x-goog-api-key": _env("GEMINI_API_KEY")})
        cand = (out.get("candidates") or [{}])[0]
        text = "".join(p.get("text", "") for p in (cand.get("content") or {}).get("parts", []))
        return {"text": text.strip(), "usage": out.get("usageMetadata", {}), "finish": cand.get("finishReason")}
    return _cached("gemini", payload, call)


GROQ_MODEL = os.environ.get("BENCH_GROQ_MODEL", "openai/gpt-oss-120b")


def groq(system, user, max_tokens=300, model=GROQ_MODEL, key_name="GROQ_API_KEY"):
    """Text from Groq (OpenAI-compatible), temperature 0."""
    payload = {"model": model, "system": system, "user": user, "max_tokens": max_tokens, "reasoning": "low"}

    def call():
        body = {"model": model, "temperature": 0, "max_tokens": max_tokens,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        if "gpt-oss" in model:
            body["reasoning_effort"] = "low"  # grading needs little reasoning; keeps each call small
        out = _post("https://api.groq.com/openai/v1/chat/completions", body,
                    {"Authorization": f"Bearer {_env(key_name)}"})
        return {"text": out["choices"][0]["message"]["content"].strip(), "usage": out.get("usage", {})}
    return _cached("groq", payload, call)


OPENAI_MODEL = os.environ.get("BENCH_OPENAI_MODEL", "gpt-4o-mini")
# list prices per 1M tokens used for the running spend estimate (check the OpenAI dashboard for actual billing)
OPENAI_PRICE = {"gpt-4o-mini": (0.15, 0.60)}
SPEND_CAP_USD = float(os.environ.get("BENCH_OPENAI_CAP_USD", "1.0"))  # this harness stops before estimated spend passes it
_spent = {"usd": 0.0}


def openai_chat(system, user, max_tokens=300, model=OPENAI_MODEL, json_mode=True):
    """Text from OpenAI chat completions, temperature 0. Cached; stops if the estimated spend passes SPEND_CAP_USD."""
    payload = {"model": model, "system": system, "user": user, "max_tokens": max_tokens, "json": json_mode}

    def call():
        if _spent["usd"] >= SPEND_CAP_USD:
            raise SystemExit(f"estimated OpenAI spend reached the harness cap (${SPEND_CAP_USD}); raise BENCH_OPENAI_CAP_USD")
        body = {"model": model, "temperature": 0, "max_tokens": max_tokens,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        out = _post("https://api.openai.com/v1/chat/completions", body, {"Authorization": f"Bearer {_env('OPENAI_API_KEY')}"})
        usage = out.get("usage", {})
        pin, pout = OPENAI_PRICE.get(model, (0.15, 0.60))
        _spent["usd"] += usage.get("prompt_tokens", 0) * pin / 1e6 + usage.get("completion_tokens", 0) * pout / 1e6
        return {"text": out["choices"][0]["message"]["content"].strip(), "usage": usage}
    return _cached("openai", payload, call)


def openai_spent():
    """Estimated USD spent on uncached OpenAI calls in this process."""
    return round(_spent["usd"], 4)
