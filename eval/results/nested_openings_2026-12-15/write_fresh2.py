"""Fresh test questions for the chat-opening change (README.md). An OpenAI GPT model writes them; counts only printed.
    .venv/bin/python eval/results/nested_openings_2026-12-15/write_fresh.py"""
import json, pathlib, urllib.request
R = pathlib.Path(__file__).resolve().parent
ROOT = R.parents[2]
k = next(l.split("=", 1)[1].strip().strip('"\'') for l in (ROOT / ".env").read_text().splitlines() if l.startswith("OPENAI_API_KEY="))
def chat(p):
    body = {"model": "gpt-4.1", "temperature": 1.0, "response_format": {"type": "json_object"},
            "messages": [{"role": "user", "content": p}]}
    req = urllib.request.Request("https://api.openai.com/v1/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Authorization": "Bearer " + k, "Content-Type": "application/json"})
    return json.loads(json.loads(urllib.request.urlopen(req, timeout=180).read())["choices"][0]["message"]["content"])
KIND = {
 "one_step": "ONE-STEP questions: each asks for a single fact about a named thing (person, city, company, band, "
             "club, book, river, ...), e.g. a capital, a founder, a birthplace, a captain, a rival, a genre. The "
             "answer needs exactly one fact.",
 "nested": "NESTED questions: each asks for a fact about something that is itself described by another fact about "
           "a named thing, so answering needs two facts in a row, e.g. asking about the founder of the company "
           "that makes a named product. Only the starting thing is named.",
}
STYLE = {
 "plain": "Ask the question directly, with no opening words.",
 "opening": "Start each question with a short casual opening a person might type before asking (a few words "
            "followed by a colon or a comma), then the question. Vary the openings; use your own.",
}
out = []
for kind, kd in KIND.items():
    for style, sd in STYLE.items():
        for batch in range(2):
            p = (f"Write 40 different questions a user might ask a chat assistant. {kd} {sd} Vary topics, wording and "
                 "question words (what/who/where/which). Real-sounding names. One sentence each, ending with '?'. "
                 'Return JSON {"questions": [...]}')
            qs = [q for q in chat(p).get("questions", []) if isinstance(q, str) and q.strip().endswith("?")]
            out += [{"q": q.strip(), "kind": kind, "style": style} for q in qs]
seen, uniq = set(), []
for x in out:
    if x["q"].lower() not in seen:
        seen.add(x["q"].lower()); uniq.append(x)
json.dump(uniq, open(R / "fresh_questions2.json", "w"), indent=1, ensure_ascii=False)
import collections
print(len(uniq), dict(collections.Counter((x["kind"], x["style"]) for x in uniq)))
