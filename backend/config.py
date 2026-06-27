"""Central configuration, loaded from the environment (.env).

Single source of truth for paths, model names, and retrieval params so the
ingestion pipeline, API, and evaluation harness all stay in sync.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# Resolve paths relative to the repo root, not the caller's CWD, so ingestion
# and the API always point at the same vector store.
REPO_ROOT = Path(__file__).resolve().parent.parent

# --- LLM provider ---
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "gemini").strip().lower()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash").strip()

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "gemma4:12b").strip()
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434").strip()

# --- Embeddings (local, free, offline) ---
EMBEDDING_MODEL = os.getenv(
    "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
).strip()

# --- Vector store ---
_persist = os.getenv("CHROMA_PERSIST_PATH", "./backend/data/chroma_db").strip()
CHROMA_PERSIST_PATH = (
    _persist if os.path.isabs(_persist) else str((REPO_ROOT / _persist).resolve())
)
CHROMA_COLLECTION = os.getenv("CHROMA_COLLECTION", "ses_ops_docs").strip()

# --- Retrieval ---
TOP_K_RESULTS = int(os.getenv("TOP_K_RESULTS", "5"))
SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.3"))

# --- Chunking ---
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "512"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "50"))

# --- API ---
CORS_ORIGINS = [
    o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()
]

# --- Paths ---
SOURCES_PATH = REPO_ROOT / "backend" / "data" / "sources.json"

# --- Evaluation ---
DEEPEVAL_JUDGE_MODEL = os.getenv("DEEPEVAL_JUDGE_MODEL", GEMINI_MODEL).strip()
