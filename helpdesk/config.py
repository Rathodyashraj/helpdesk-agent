"""Central configuration. Every value can be overridden with an environment variable (see .env.example)."""
import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
DOCS_DIR = DATA_DIR / "docs"
COURSES_CSV = DATA_DIR / "courses.csv"
SLOTS_CSV = DATA_DIR / "slots.csv"
INSTRUCTORS_CSV = DATA_DIR / "instructors.csv"

# --- Ollama -----------------------------------------------------------------
OLLAMA_API_BASE = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")
# LiteLLM reads OLLAMA_API_BASE from the environment, so make sure it is set.
os.environ.setdefault("OLLAMA_API_BASE", OLLAMA_API_BASE)

# Chat model used by the agents. "ollama_chat/<model>" routes through LiteLLM to Ollama.
CHAT_MODEL = os.getenv("HELPDESK_MODEL", "ollama_chat/qwen3:8b")
# Optional sampling temperature (empty = use the model's default from Ollama).
TEMPERATURE = os.getenv("HELPDESK_TEMPERATURE", "")

# --- RAG --------------------------------------------------------------------
EMBED_MODEL = os.getenv("HELPDESK_EMBED_MODEL", "nomic-embed-text")
CHROMA_DIR = Path(os.getenv("HELPDESK_CHROMA_DIR", str(ROOT_DIR / "chroma_db")))
COLLECTION_NAME = os.getenv("HELPDESK_COLLECTION", "institute_policies")
TOP_K = int(os.getenv("HELPDESK_TOP_K", "4"))
