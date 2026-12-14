import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env",override=True)

@dataclass(frozen=True)
class Settings:
    google_api_key: str
    embedding_model: str
    chat_model: str
    chunk_size: int
    chunk_overlap: int
    retrieval_k: int
    pdf_dir: Path
    vector_db_dir: Path
    collection_name: str

    api_max_attempts: int = 2
    api_timeout_seconds: float = 30.0
    api_retry_initial_delay: float = 1.0
    api_retry_max_delay: float = 5.0
    api_retry_exp_base: float = 2.0
    api_retry_jitter: float = 0.5

def get_settings() -> Settings:
    api_key = os.getenv("GOOGLE_API_KEY", "").strip()
    if not api_key:
        raise ValueError(
            "GOOGLE_API_KEY is missing. Copy .env.example to .env and add your Google AI API key."
        )

    chunk_size = int(os.getenv("CHUNK_SIZE", "1000"))
    chunk_overlap = int(os.getenv("CHUNK_OVERLAP", "200"))
    if chunk_size <= 0 or chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("Set CHUNK_SIZE > 0 and 0 <= CHUNK_OVERLAP < CHUNK_SIZE.")


    api_max_attempts = int(
        os.getenv("API_MAX_ATTEMPTS", "2")
    )

    api_timeout_seconds = float(
        os.getenv("API_TIMEOUT_SECONDS", "30")
    )

    api_retry_initial_delay = float(
        os.getenv("API_RETRY_INITIAL_DELAY", "1.0")
    )

    api_retry_max_delay = float(
        os.getenv("API_RETRY_MAX_DELAY", "5.0")
    )

    api_retry_exp_base = float(
        os.getenv("API_RETRY_EXP_BASE", "2.0")
    )

    api_retry_jitter = float(
        os.getenv("API_RETRY_JITTER", "0.5")
    )

    if not 1 <= api_max_attempts <= 2:
        raise ValueError(
            "API_MAX_ATTEMPTS must be 1 or 2."
        )

    if not 0 < api_timeout_seconds <= 120:
        raise ValueError(
            "API_TIMEOUT_SECONDS must be greater "
            "than 0 and at most 120."
        )

    if not (
        0 < api_retry_initial_delay
        <= api_retry_max_delay
        <= 60
    ):
        raise ValueError(
            "Invalid API retry delay configuration."
        )

    if not 1 <= api_retry_exp_base <= 5:
        raise ValueError(
            "API_RETRY_EXP_BASE must be between 1 and 5."
        )

    if not 0 <= api_retry_jitter <= 5:
        raise ValueError(
            "API_RETRY_JITTER must be between 0 and 5."
        )

    return Settings(
        google_api_key=api_key,
        embedding_model=os.getenv("EMBEDDING_MODEL", "gemini-embedding-001"),
        chat_model=os.getenv("CHAT_MODEL", "gemini-3.5-flash-lite"),
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        retrieval_k=int(os.getenv("RETRIEVAL_K", "4")),
        pdf_dir=PROJECT_ROOT / os.getenv("PDF_DIR", "data/pdfs"),
        vector_db_dir=PROJECT_ROOT / os.getenv("VECTOR_DB_DIR", "data/chroma"),
        collection_name=os.getenv("COLLECTION_NAME", "pdf_knowledge_base"),

        api_max_attempts=api_max_attempts,
        api_timeout_seconds=api_timeout_seconds,
        api_retry_initial_delay=api_retry_initial_delay,
        api_retry_max_delay=api_retry_max_delay,
        api_retry_exp_base=api_retry_exp_base,
        api_retry_jitter=api_retry_jitter,
    )
