"""
Pro / Cloud waitlist signups (https://www.recallic.com/pricing), kept by the demo gate in Upstash Redis
(deploy/cloudflare/demo-gate/src/index.js, `waitlist`).

    python3 scripts/waitlist.py                 totals: by plan, by what people would pay, by team size, by country
    python3 scripts/waitlist.py --list          every signup (emails included: for your eyes, not for slides)
    python3 scripts/waitlist.py --csv out.csv   export everything to a CSV file
    python3 scripts/waitlist.py --delete EMAIL  remove someone who asked to be removed (from both plans)

Needs UPSTASH_REDIS_REST_URL and UPSTASH_REDIS_REST_TOKEN in the environment or in .env.
"""
import argparse
import collections
import csv
import json
import os
import pathlib
import urllib.request

PAY_ORDER = ["nothing", "under $20", "$20-100", "$100-500", "$500+", "not sure", None]
TEAM_ORDER = ["just me", "2-10", "11-50", "51-500", "500+", None]
FRAMEWORK_ORDER = ['claude-code-cursor', 'langchain', 'vercel-ai', 'llama-index', 'crewai', 'n8n-dify', 'own-code', 'other'] + [None]
VOLUME_ORDER = ['under 100', '100-1k', '1k-10k', '10k-100k', '100k+', 'not sure'] + [None]


def env(name):
    if os.environ.get(name):
        return os.environ[name]
    f = pathlib.Path(__file__).resolve().parents[1] / ".env"
    for line in f.read_text().splitlines() if f.exists() else []:
        k, _, v = line.partition("=")
        if k.strip() == name:
            return v.strip().strip('"').strip("'")
    raise SystemExit(f"{name} is not set")


URL, TOKEN = env("UPSTASH_REDIS_REST_URL").rstrip("/"), env("UPSTASH_REDIS_REST_TOKEN")


def redis(*commands):
    req = urllib.request.Request(f"{URL}/pipeline", data=json.dumps(list(commands)).encode(),
                                 headers={"Authorization": f"Bearer {TOKEN}"})
    return [x["result"] for x in json.load(urllib.request.urlopen(req))]


def entries():
    flat = redis(["HGETALL", "waitlist"])[0] or []
    out = []
    for value in flat[1::2]:
        try:
            out.append(json.loads(value))
        except ValueError:
            pass
    return sorted(out, key=lambda e: e.get("first_signup") or "")


def table(title, counter, order):
    print(f"\n{title}")
    for key in order + [k for k in counter if k not in order]:
        if counter.get(key):
            print(f"  {str(key if key is not None else 'not answered'):16} {counter[key]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--csv", default=None)
    ap.add_argument("--delete", default=None, metavar="EMAIL")
    args = ap.parse_args()

    if args.delete:
        email = args.delete.strip().lower()
        removed = redis(["HDEL", "waitlist", f"pro:{email}", f"cloud:{email}"])[0]
        print(f"removed {removed} signup(s) for {email}")
        return

    es = entries()
    if args.csv:
        with open(args.csv, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["plan", "email", "team_size", "pay_monthly", "framework", "messages_per_day",
                                              "use_case", "country",
                                              "first_signup", "last_signup"])
            w.writeheader()
            for e in es:
                w.writerow({k: e.get(k) for k in w.fieldnames})
        print(f"wrote {len(es)} signups to {args.csv}")
        return
    if args.list:
        for e in es:
            print(f"{e.get('first_signup', '')[:10]}  {e.get('plan', ''):5}  {e.get('email', ''):35}  "
                  f"pay {str(e.get('pay_monthly')):10}  team {str(e.get('team_size')):8}  "
                  f"{str(e.get('framework')):18}  {str(e.get('messages_per_day')):9}  {e.get('country') or ''}  "
                  f"{(e.get('use_case') or '')[:60]}")
        return

    people = {e.get("email") for e in es}
    print(f"signups: {len(es)} ({len(people)} people)")
    for plan in ("pro", "cloud"):
        sub = [e for e in es if e.get("plan") == plan]
        if not sub:
            continue
        print(f"\n== {plan.upper()}: {len(sub)}")
        paying = sum(1 for e in sub if e.get("pay_monthly") in ("under $20", "$20-100", "$100-500", "$500+"))
        print(f"  would pay something: {paying} of {len(sub)}")
        table("  per month they'd expect to pay", collections.Counter(e.get("pay_monthly") for e in sub), PAY_ORDER)
        table("  team size", collections.Counter(e.get("team_size") for e in sub), TEAM_ORDER)
        table("  framework", collections.Counter(e.get("framework") for e in sub), FRAMEWORK_ORDER)
        table("  messages per day", collections.Counter(e.get("messages_per_day") for e in sub), VOLUME_ORDER)
        table("  country", collections.Counter(e.get("country") for e in sub), [])


if __name__ == "__main__":
    main()
