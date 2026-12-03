#!/bin/sh
# Starts the vector engine (loopback only) and the API. All state lives in /data:
#   /data/.internal_key   engine secret (generated on first start)
#   /data/...             SQLite databases, fitted files, downloaded models (/data/models)
set -e
cd /app
if [ -z "$RECALLIC_INTERNAL_KEY" ]; then
  [ -s /data/.internal_key ] || python -c "import secrets; print(secrets.token_hex(32))" > /data/.internal_key
  chmod 600 /data/.internal_key
  RECALLIC_INTERNAL_KEY=$(cat /data/.internal_key); export RECALLIC_INTERNAL_KEY
fi

# first start: the admin API key. It is never printed (logs are kept and often shipped elsewhere):
#   RECALLIC_ADMIN_KEY set (hosts without a shell, e.g. Render's generated value) -> that key becomes the admin key
#   otherwise -> a new key is written to /data/.admin_key, readable only inside the container
python - <<'PY'
import os
from backend.api import keys
if not keys.list_keys():
    given = os.environ.get("RECALLIC_ADMIN_KEY", "").strip()
    line = "=" * 72
    if given:
        keys.register(given, "admin", role="admin", label="RECALLIC_ADMIN_KEY")
        msg = " Recallic admin API key: the value of RECALLIC_ADMIN_KEY (not printed)."
    else:
        key = keys.create("admin", role="admin", label="docker first start")
        fd = os.open("/data/.admin_key", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(key + "\n")
        msg = (" Recallic admin API key saved to /data/.admin_key (not printed). Read it, store it, then delete it:\n"
               "   docker compose exec recallic cat /data/.admin_key\n"
               "   docker compose exec recallic rm /data/.admin_key")
    print(f"\n{line}\n{msg}\n Create user keys with:  docker compose exec recallic python -m backend.tools.keys create --user <name>\n{line}\n", flush=True)
PY

# download (first start only, into /data/models) and load the models before taking requests
echo "Preparing models (first start downloads ~700 MB into the data volume)..."
python - <<'PY'
from backend.brain.models.model_router import ModelRouter
from backend.brain.features.answer_check import AnswerChecker
from backend.brain.features.reranker import Reranker
assert ModelRouter().get_embedding("warm up"), "embedding model failed to load"
AnswerChecker.from_config()
from backend.brain.features.reranker import config as rerank_config
if rerank_config()["preload"]:
    Reranker.from_config(force=True)   # deep recall (recall.rerank)
print("models ready", flush=True)
PY

memory_service &
ENGINE=$!
trap 'kill $ENGINE 2>/dev/null' EXIT INT TERM
exec python server.py
