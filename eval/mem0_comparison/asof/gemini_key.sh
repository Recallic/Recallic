# source-able: exports ONLY the Gemini key from .env (quotes stripped); never the whole file
GEMINI_API_KEY=$(awk -F= '$1=="GEMINI_API_KEY"{print substr($0, index($0,"=")+1)}' /Users/ayishikdas/Projects/recallix/.env | tr -d '"' | tr -d "'"); export GEMINI_API_KEY
unset OPENAI_API_KEY
