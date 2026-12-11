import os
from dataclasses import dataclass
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env",override=True)


def _get_setting(name: str, default: str = "") -> str:
    value = os.getenv(name)
    if value is not None:
        return value

    try:
        return str(st.secrets.get(name, default))
    except FileNotFoundError:
        return default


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

def get_settings() -> Settings:
    api_key = _get_setting("GOOGLE_API_KEY").strip()
    if not api_key:
        raise ValueError(
            "GOOGLE_API_KEY is missing. Set it in Streamlit secrets, an environment variable, "
            "or a local .env file."
        )

    chunk_size = int(_get_setting("CHUNK_SIZE", "1000"))
    chunk_overlap = int(_get_setting("CHUNK_OVERLAP", "200"))
    if chunk_size <= 0 or chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("Set CHUNK_SIZE > 0 and 0 <= CHUNK_OVERLAP < CHUNK_SIZE.")

    return Settings(
        google_api_key=api_key,
        embedding_model=_get_setting("EMBEDDING_MODEL", "gemini-embedding-001"),
        chat_model=_get_setting("CHAT_MODEL", "gemini-3.5-flash-lite"),
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        retrieval_k=int(_get_setting("RETRIEVAL_K", "4")),
        pdf_dir=PROJECT_ROOT / _get_setting("PDF_DIR", "data/pdfs"),
        vector_db_dir=PROJECT_ROOT / _get_setting("VECTOR_DB_DIR", "data/chroma"),
        collection_name=_get_setting("COLLECTION_NAME", "pdf_knowledge_base"),
    )
