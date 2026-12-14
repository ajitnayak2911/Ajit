
from pathlib import Path

from .pipeline import RAGPipeline
from .agentic_graph import create_agentic_graph
from .hybrid_retriever import HybridRetriever
from .index_state import INDEX_LOCK


class HybridRefreshError(RuntimeError):
    """Database committed but sparse refresh failed."""


class AgenticRAGPipeline(RAGPipeline):

    def __init__(self, settings, use_hybrid=True):
        with INDEX_LOCK:
            pass
            super().__init__(settings)

            self.use_hybrid = use_hybrid
            self.hybrid_retriever = None

            if self.use_hybrid:
                self.hybrid_retriever = HybridRetriever(
                    vector_store=self.vector_store,
                    retrieval_k=settings.retrieval_k,
                    rrf_k=60,
                    index_state=self.index_state,
                )

                self.hybrid_retriever.refresh_index()

            self.agentic_graph = create_agentic_graph(
                llm=self.llm,
                vector_store=self.vector_store,
                retrieval_k=settings.retrieval_k,
                hybrid_retriever=self.hybrid_retriever,
            )

    def index_pdf(self, pdf_path: str | Path) -> int:
        """Index a PDF and synchronize the BM25 index."""

        with INDEX_LOCK:
            self.index_state.require_healthy()
            chunk_count = super().index_pdf(pdf_path)

            if self.hybrid_retriever is not None:
                try:
                    self.hybrid_retriever.refresh_index()
                except Exception as exc:
                    raise HybridRefreshError(
                        "Document indexed successfully, but keyword "
                        "index refresh failed. Retrieval will retry "
                        "the refresh before using the keyword index."
                    ) from exc

            return chunk_count

    def ask(
        self,
        question: str,
        chat_history: list | None = None,
    ) -> dict:

        with INDEX_LOCK:
            self.index_state.require_healthy()
            if self.hybrid_retriever is not None:
                self.hybrid_retriever.ensure_current()
            question = question.strip()

            if not question:
                raise ValueError("Enter a question.")

            initial_state = {
                "original_question": question,
                "question": question,
                "chat_history": chat_history or [],
                "search_query": question,
                "documents": [],
                "context": "",
                "sources": [],
                "answer": "",
                "retry_count": 0,
                "correction_count": 0,
                "retrieval_relevant": False,
                "answer_grounded": False,
                "clarification_required": False,
                "clarification_question": "",
                "trace": [],
            }

            result = self.agentic_graph.invoke(initial_state)

            return {
                "answer": result.get("answer", ""),
                "sources": result.get("sources", []),
                "trace": result.get("trace", []),
                "retry_count": result.get("retry_count", 0),
                "correction_count": result.get(
                    "correction_count",
                    0,
                ),
                "contextualized_question": result.get(
                    "question",
                    question,
                ),
                "clarification_required": result.get(
                    "clarification_required",
                    False,
                ),
                "clarification_question": result.get(
                    "clarification_question",
                    "",
                ),
            }
