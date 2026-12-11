from pathlib import Path
from langchain_google_genai import ChatGoogleGenerativeAI

from .document_loader import load_pdf
from .chunker import split_documents
from .vector_store import create_embeddings, create_vector_store

SYSTEM_INSTRUCTIONS = """You are a document question-answering assistant.
Answer using only the retrieved context below.
If the context does not contain the answer, say:
"I don't know based on the provided documents."
Do not invent policy rules, numbers, dates, or exceptions.
When useful, mention the source filename and page number.
"""

class RAGPipeline:
    def __init__(self, settings):
        self.settings = settings
        self.embeddings = create_embeddings(
            settings.google_api_key,
            settings.embedding_model,
        )
        self.vector_store = create_vector_store(
            settings.vector_db_dir,
            settings.collection_name,
            self.embeddings,
        )
        self.llm = ChatGoogleGenerativeAI(
            model=settings.chat_model,
            google_api_key=settings.google_api_key,
            temperature=0,
        )

    def index_pdf(self, pdf_path: str | Path) -> int:
        """Replace existing chunks for this PDF, then index the latest content."""
        path = Path(pdf_path).resolve()
        documents = load_pdf(path)
        chunks = split_documents(
            documents,
            chunk_size=self.settings.chunk_size,
            chunk_overlap=self.settings.chunk_overlap,
        )

        existing = self.vector_store.get(where={"source": str(path)})
        existing_ids = existing.get("ids", [])
        if existing_ids:
            self.vector_store.delete(ids=existing_ids)

        if chunks:
            self.vector_store.add_documents(chunks)
        return len(chunks)

    def ask(self, question: str) -> dict:
        question = question.strip()
        if not question:
            raise ValueError("Enter a question.")

        matches = self.vector_store.similarity_search_with_score(
            question,
            k=self.settings.retrieval_k,
        )
        if not matches:
            return {
                "answer": "I don't know based on the provided documents. No relevant indexed content was found.",
                "sources": [],
            }

        context_parts = []
        source_labels = []
        seen_sources = set()
        for document, score in matches:
            file_name = document.metadata.get("file_name", "Unknown file")
            page = document.metadata.get("page", "Unknown page")
            context_parts.append(
                f"[Source: {file_name}, page: {page}]\n{document.page_content}"
            )
            label = f"{file_name}, page {page}"
            if label not in seen_sources:
                seen_sources.add(label)
                source_labels.append(label)

        prompt = (
            f"{SYSTEM_INSTRUCTIONS}\n\n"
            f"Retrieved context:\n\n{chr(10).join(context_parts)}\n\n"
            f"Question: {question}\n\n"
            "Answer:"
        )
        response = self.llm.invoke(prompt)
        answer = response.content
        if isinstance(answer, list):
            answer = "\n".join(
                item.get("text", str(item)) if isinstance(item, dict) else str(item)
                for item in answer
            )
        return {"answer": str(answer), "sources": source_labels}
