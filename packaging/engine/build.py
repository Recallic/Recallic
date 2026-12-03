"""
Builds the `recallic-engine` wheel: Recallic's memory pipeline for embedded use (LocalMemory), no server.

    .venv/bin/python packaging/engine/build.py            # -> packaging/engine/dist/recallic_engine-<ver>-py3-none-any.whl

Copies the modules embedded mode uses from backend/ into a `recallic_engine` package, rewriting `backend.` imports,
and bundles config.yaml and the fitted *.default.json files. Licensed FSL-1.1-ALv2 (the repo's LICENSE), unlike the
Apache-2.0 client SDK `recallic`. Not included: the HTTP server, the C++ engine, tools, experiment models.
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STAGE = HERE / "stage"
PKG = STAGE / "recallic_engine"

INCLUDE = [  # relative to backend/
    "__init__.py", "settings.py", "embedded.py",
    "brain", "utils",
    "api/deps.py",
    "tools/portable.py",
]
SKIP_DIRS = {"__pycache__", "workers"}  # the background scheduler is server-only
_IMPORT = re.compile(r"(?<![\w.])backend(?=\.|\s+import\b)")


def _copy(src, dst):
    if src.is_dir():
        for p in src.rglob("*"):
            if any(part in SKIP_DIRS for part in p.relative_to(src).parts) or p.suffix == ".pyc":
                continue
            if p.is_file():
                _copy(p, dst / p.relative_to(src))
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.suffix == ".py":
        dst.write_text(_IMPORT.sub("recallic_engine", src.read_text()))
    else:
        shutil.copyfile(src, dst)


def main():
    shutil.rmtree(STAGE, ignore_errors=True)
    for rel in INCLUDE:
        src = ROOT / "backend" / rel
        if not src.exists():
            sys.exit(f"missing {src}")
        _copy(src, PKG / rel)
    for d in [p for p in PKG.rglob("*") if p.is_dir()]:  # every folder a package (some have no __init__.py)
        (d / "__init__.py").touch(exist_ok=True)
    shutil.copyfile(ROOT / "config.yaml", PKG / "config.yaml")
    for name in ("pyproject.toml", "README.md"):
        shutil.copyfile(HERE / name, STAGE / name)
    for name in ("LICENSE", "NOTICE"):
        shutil.copyfile(ROOT / name, STAGE / name)
    leftovers = [str(p.relative_to(STAGE)) for p in PKG.rglob("*.py") if re.search(r"(?<![\w.])backend\.", p.read_text())]
    if leftovers:
        print("note: 'backend.' still mentioned (strings/comments) in:", ", ".join(leftovers))
    (HERE / "dist").mkdir(exist_ok=True)
    subprocess.run(["uv", "build", "--wheel", "--sdist", str(STAGE), "-o", str(HERE / "dist")], check=True)


if __name__ == "__main__":
    main()
