# source-able: exports ONLY the OpenAI key from .env (quotes stripped); never the whole file
OPENAI_API_KEY=$(awk -F= '$1=="OPENAI_API_KEY"{print substr($0, index($0,"=")+1)}' /Users/ayishikdas/Projects/recallix/.env | tr -d '"' | tr -d "'"); export OPENAI_API_KEY
unset HF_HUB_OFFLINE
