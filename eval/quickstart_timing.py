"""
Time the README's embedded quick start the way a new user meets it: a fresh virtualenv, `pip install "recallic[local]"`
from PyPI, a first run with an empty model cache (the models download), then a second run (models cached).

    python eval/quickstart_timing.py eval/results/quickstart/quickstart_<date>.json

Downloads about 600 MB of models into a temporary folder, deleted afterwards. Timings depend on the machine and the
network; the result file records both. No LLM, no API key.
"""
import json
import pathlib
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone

SNIPPET = r'''
import json, time
t0 = time.perf_counter()
from recallic import LocalMemory
mem = LocalMemory("./recallic-data")
opened = time.perf_counter() - t0
mem.store("I worked at Infosys for three years.")
mem.store("I joined Zoho last week!")
work = mem.recall("Where do I work?")["answer"]["text"]
dentist = mem.recall("When is my dentist appointment?")["status"]
store_ms, recall_ms = [], []
for i in range(20):
    t = time.perf_counter(); mem.store(f"Note {i}: the build server is called hal-{i}."); store_ms.append(1000 * (time.perf_counter() - t))
for q in ["Where do I work?", "What is the build server called?", "Where did I work before?"] * 3:
    t = time.perf_counter(); mem.recall(q); recall_ms.append(1000 * (time.perf_counter() - t))
store_ms.sort(); recall_ms.sort()
print("RESULT " + json.dumps({"open_s": round(opened, 2), "where_do_i_work": work, "dentist_status": dentist,
                              "store_ms_median_of_20": round(store_ms[10], 1), "recall_ms_median_of_9": round(recall_ms[4], 1)}))
'''


def run(cmd, **kw):
    t = time.perf_counter()
    out = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if out.returncode:
        sys.exit(f"failed: {cmd}\n{out.stderr[-2000:]}")
    return time.perf_counter() - t, out.stdout


def main():
    dest = pathlib.Path(sys.argv[1])
    work = pathlib.Path(tempfile.mkdtemp(prefix="recallic-qs-"))
    try:
        venv, hf = work / "venv", work / "hf"
        run([sys.executable, "-m", "venv", str(venv)])
        py = str(venv / "bin" / "python")
        install_s, _ = run([py, "-m", "pip", "install", "-q", "--no-cache-dir", "recallic[local]"])  # cold, like a new user
        versions = json.loads(run([py, "-I", "-c", "import json, importlib.metadata as m; print(json.dumps("
                                   "{p: m.version(p) for p in ('recallic', 'recallic-engine')}))"])[1])
        env = {"HF_HOME": str(hf), "PATH": "/usr/bin:/bin"}
        runs = {}
        for name in ("first_run", "second_run"):
            data = work / name
            data.mkdir()
            secs, out = run([py, "-I", "-c", SNIPPET], cwd=data, env=env)
            line = next(x for x in out.splitlines() if x.startswith("RESULT "))
            runs[name] = {"seconds": round(secs, 1), **json.loads(line[7:])}
        size = sum(f.stat().st_size for f in hf.rglob("*") if f.is_file() and not f.is_symlink())  # blobs once, not via links
        result = {
            "date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "machine": f"{platform.system()} {platform.machine()} ({platform.processor() or 'unknown cpu'})",
            "python": platform.python_version(), "packages": versions,
            "install_seconds": round(install_s, 1),
            "models_downloaded_mb": round(size / 1e6),
            **runs,
            "note": "first_run starts with an empty model cache, so it includes downloading the models; second_run "
                    "reuses them. Network speed varies, so install and first-run times are this machine's only.",
        }
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(result, indent=1) + "\n")
        print(json.dumps(result, indent=1))
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
