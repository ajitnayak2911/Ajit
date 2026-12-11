from pathlib import Path
from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings

def create_embeddings(api_key: str, model_name: str):
    return GoogleGenerativeAIEmbeddings(
        model=model_name,
        google_api_key=api_key,
    )

def create_vector_store(
    persist_directory: Path,
    collection_name: str,
    embeddings,
) -> Chroma:
    persist_directory.mkdir(parents=True, exist_ok=True)
    return Chroma(
        collection_name=collection_name,
        embedding_function=embeddings,
        persist_directory=str(persist_directory),
    )
