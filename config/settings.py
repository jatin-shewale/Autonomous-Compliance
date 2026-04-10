import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Base paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
EMBEDDINGS_DIR = DATA_DIR / "embeddings"
LOGS_DIR = DATA_DIR / "logs"
OUTPUTS_DIR = BASE_DIR / "outputs"
REPORTS_DIR = OUTPUTS_DIR / "reports"
DRAFTS_DIR = OUTPUTS_DIR / "drafts"

# Ensure folders exist
for target in [RAW_DIR, PROCESSED_DIR, EMBEDDINGS_DIR, LOGS_DIR, REPORTS_DIR, DRAFTS_DIR]:
    target.mkdir(parents=True, exist_ok=True)

# LLM (Ollama-powered)
OLLAMA_HOST: str = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "llama3")
OLLAMA_MAX_TOKENS: int = int(os.getenv("OLLAMA_MAX_TOKENS", "1400"))
OLLAMA_TIMEOUT: float = float(os.getenv("OLLAMA_TIMEOUT", "180"))
LLM_SYSTEM_PROMPT: str = os.getenv(
    "LLM_SYSTEM_PROMPT",
    "You are a precise, hallucination-averse regulatory compliance expert assisting an Indian bank.",
)
PIPELINE_MAX_REPORT_ITEMS: int = int(os.getenv("PIPELINE_MAX_REPORT_ITEMS", "3"))

# Embeddings (sentence-transformers)
EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-mpnet-base-v2")

# ChromaDB storage
CHROMA_PERSIST_DIR: str = os.getenv("CHROMA_PERSIST_DIR", str(EMBEDDINGS_DIR))
CHROMA_COLLECTION_CURRENT = "rbi_current"
CHROMA_COLLECTION_PREVIOUS = "rbi_previous"

# Chunking
CHUNK_SIZE = 800  # characters per chunk
CHUNK_OVERLAP = 100
SIMILARITY_THRESHOLD = 0.85  # below this → clause considered changed
RAG_TOP_K = int(os.getenv("RAG_TOP_K", "5"))

# Logging
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
USE_SAMPLE_DOCS: bool = os.getenv("USE_SAMPLE_DOCS", "true").lower() == "true"
