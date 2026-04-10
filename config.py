import os
from dotenv import load_dotenv

load_dotenv()

# ── LLM providers ─────────────────────────────────────────────────
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")

# Model names (overridable via .env)
PRIMARY_LLM_MODEL = os.getenv("PRIMARY_LLM_MODEL", "gemini-2.5-pro")         # long context / PDFs / video
FAST_LLM_MODEL = os.getenv("FAST_LLM_MODEL", "gemini-2.5-flash")             # intent, chat, URLs
REASONING_LLM_MODEL = os.getenv("REASONING_LLM_MODEL", "claude-sonnet-4-6")  # brain map, quiz eval
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "models/text-embedding-004")

# ── Main backend DB (iqore Node app — brain map reads/writes) ─────
IQ_DB_NAME = os.getenv("IQ_DB_NAME", "iqore")
IQ_DB_USER = os.getenv("IQ_DB_USER", "postgres")
IQ_DB_PASSWORD = os.getenv("IQ_DB_PASSWORD", "postgres")
IQ_DB_HOST = os.getenv("IQ_DB_HOST", "iqore_postgres")
IQ_DB_PORT = int(os.getenv("IQ_DB_PORT", 5432))

# ── ML service own DB (chat logs, Phase 4 episodic memory) ────────
DB_NAME = os.getenv("DB_NAME", "iqore_ml")
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres")
DB_HOST = os.getenv("DB_HOST", "postgres")
DB_PORT = int(os.getenv("DB_PORT", 5432))

# ── Quiz settings ─────────────────────────────────────────────────
QUIZ_MAX_QUESTIONS = int(os.getenv("QUIZ_MAX_QUESTIONS", 10))
