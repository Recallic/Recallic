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


def _post(url, body, headers, tries=8):
    data = json.dumps(body).encode()
    for attempt in range(tries):
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json",
                                                              "User-Agent": "recallic-eval", **headers})
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")[:300]
            if e.code in (429, 500, 502, 503, 504):
                wait = min(120, 5 * 2 ** attempt)
                print(f"  {e.code}; waiting {wait}s ({detail[:120]!r})", flush=True)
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
    payload = {"model": model, "system": system, "user": user, "max_tokens": max_tokens}

    def call():
        body = {"model": model, "temperature": 0, "max_tokens": max_tokens,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        out = _post("https://api.groq.com/openai/v1/chat/completions", body,
                    {"Authorization": f"Bearer {_env(key_name)}"})
        return {"text": out["choices"][0]["message"]["content"].strip(), "usage": out.get("usage", {})}
    return _cached("groq", payload, call)
