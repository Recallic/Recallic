"""
Central configuration for the Recallic backend.

Precedence (highest first): environment variables > config.yaml > defaults
documented in config.yaml. Secrets are read from the environment only.

Environment variables:
  RECALLIC_CONFIG         path to an alternative config.yaml
  RECALLIC_STORAGE_ROOT   storage directory (overrides storage.root)
  RECALLIC_ENGINE_URL     vector engine base URL (overrides engine.url)
  RECALLIC_INTERNAL_KEY   shared secret for the vector engine (required)
  RECALLIC_EMBEDDING_PROVIDER  overrides models.embedding_provider
  RECALLIC_TIMEZONE       time zone for reading and showing dates (overrides time.zone; default UTC)
  RECALLIC_CHAIN          1 / 0: switch recall.chain (chained answering of nested questions) on or off
  RECALLIC_SPLIT          1 / 0: switch recall.split (question splitter model for nested questions) on or off
  RECALLIC_SPLIT_MODEL    folder with model.onnx or splitter.pt, and splitter.json (overrides recall.split.model;
                          unset = the published model, downloaded on first use)
  RECALLIC_ACCESS_PROVIDER  access provider "module:attribute" (overrides access.provider; backend/access.py)
  CORS_ALLOWED_ORIGINS    comma-separated origins (overrides api.cors_allowed_origins)
"""
import os
import threading
from contextvars import ContextVar
from functools import lru_cache
from pathlib import Path

import yaml
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

_lock = threading.Lock()


class ConfigError(RuntimeError):
    pass


@lru_cache(maxsize=1)
def config():
    path = Path(os.environ.get("RECALLIC_CONFIG") or PROJECT_ROOT / "config.yaml")
    if not os.environ.get("RECALLIC_CONFIG") and not path.exists() and (Path(__file__).parent / "config.yaml").exists():
        path = Path(__file__).parent / "config.yaml"  # installed package (recallic-engine): the bundled defaults
    try:
        with open(path) as f:
            return yaml.safe_load(f) or {}
    except FileNotFoundError:
        raise ConfigError(f"config file not found: {path}")


def reload():
    """Drop cached configuration (tests and tools that change env vars)."""
    config.cache_clear()


def get(path, default=None):
    """Dotted lookup into config.yaml, e.g. get("recall.candidate_pool")."""
    node = config()
    for part in path.split("."):
        if not isinstance(node, dict) or part not in node:
            return default
        node = node[part]
    return node


# ---------------------------------------------------------------------------
# Time zone
# ---------------------------------------------------------------------------
def tz_name():
    """IANA name of the zone dates are read and shown in: "last week", "in March 2024" and the day a memory was
    said all depend on it (a message at 03:00 in Kolkata is the previous day in UTC). Default UTC."""
    name = (os.environ.get("RECALLIC_TIMEZONE") or get("time.zone") or "UTC").strip()
    return name if _zone(name) is not None else "UTC"


def tz():
    """The zone for date arithmetic (a tzinfo); see tz_name()."""
    return _zone(tz_name())


@lru_cache(maxsize=8)
def _zone(name):
    from datetime import timezone
    if name.upper() in ("UTC", "Z", "ETC/UTC"):
        return timezone.utc
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(name)
    except Exception:  # unknown name or no tz database: dates stay in UTC rather than failing every request
        import logging
        logging.getLogger(__name__).warning("unknown time zone %r (time.zone / RECALLIC_TIMEZONE): using UTC", name)
        return None


# ---------------------------------------------------------------------------
# Storage
# ---------------------------------------------------------------------------
# Embedded mode with several data folders in one process: the folder the current call works on (backend/embedded.py).
current_root = ContextVar("recallic_storage_root", default=None)


def storage_root():
    root = current_root.get() or os.environ.get("RECALLIC_STORAGE_ROOT") or get("storage.root", "backend/storage")
    root = Path(root)
    return root if root.is_absolute() else PROJECT_ROOT / root


def storage_path(*parts, is_dir=False):
    """Absolute path under the storage root; parent directories are created."""
    p = storage_root().joinpath(*parts)
    with _lock:
        (p if is_dir else p.parent).mkdir(parents=True, exist_ok=True)
    return str(p)


# ---------------------------------------------------------------------------
# Vector engine
# ---------------------------------------------------------------------------
def engine_url():
    return (os.environ.get("RECALLIC_ENGINE_URL") or get("engine.url") or "").rstrip("/")


def engine_mode():
    """"http" (the C++ engine, default) or "embedded" (in-process index, no engine process, no internal key)."""
    return (os.environ.get("RECALLIC_ENGINE") or get("engine.mode") or "http").strip().lower()


def engine_timeout():
    return float(get("engine.timeout_seconds", 10))


def internal_key():
    key = os.environ.get("RECALLIC_INTERNAL_KEY", "")
    if len(key) < 16:
        raise ConfigError("RECALLIC_INTERNAL_KEY is not set (>= 16 chars). "
                          "Run `python -m backend.tools.setup_env` to create one in .env.")
    return key


def hnsw_params():
    h = get("hnsw", {}) or {}
    return {"M": int(h.get("M", 16)),
            "efConstruction": int(h.get("ef_construction", 100)),
            "efSearch": int(h.get("ef_search", 50))}


# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------
def cors_origins():
    env = os.environ.get("CORS_ALLOWED_ORIGINS")
    if env:
        return [o.strip() for o in env.split(",") if o.strip()]
    return list(get("api.cors_allowed_origins", []) or [])
