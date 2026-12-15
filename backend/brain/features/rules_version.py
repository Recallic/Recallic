"""
Which version of the rules was at work.

  derived_by()           stored with every message, also when nothing was found in it: without that, a message with no
                         facts cannot say whether today's rules, or last year's, looked at it and found nothing.
  replacement_version()  the rules that decide which memory replaces which, and their settings. They run at recall, so
                         the version is in the recall's receipt, not on the memory.
"""
import functools
import hashlib
import json
from pathlib import Path

from backend import settings

from .facts import EXTRACTOR_VERSION

_BRAIN = Path(__file__).resolve().parent.parent
_REPLACEMENT_FILES = ("features/supersede.py", "features/as_of.py", "memory/truth_engine.py")


def derived_by():
    from .learned_facts import LearnedExtractor
    learned = LearnedExtractor.from_config()
    return {"extractor": EXTRACTOR_VERSION, **({"learned": learned.version} if learned is not None else {})}


@functools.lru_cache(maxsize=1)
def _code():
    # the packaged engine renames this package in its imports; the same rules must get the same version there
    text = b"\0".join((_BRAIN / f).read_bytes() for f in _REPLACEMENT_FILES).replace(b"recallic_engine", b"backend")
    return hashlib.sha256(text).digest()


def replacement_version():
    cfg = {k: settings.get(k, {}) or {} for k in ("recall.supersede", "recall.as_of")}
    return "replace-" + hashlib.sha256(_code() + json.dumps(cfg, sort_keys=True, default=str).encode()).hexdigest()[:12]
