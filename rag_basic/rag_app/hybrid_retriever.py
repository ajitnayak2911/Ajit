import re
import hashlib
import json

from langchain_core.documents import Document
from rank_bm25 import BM25Okapi
from .index_state import INDEX_LOCK


class HybridRetriever:
    """Combine dense and sparse retrieval using RRF."""

    def __init__(
        self,
        vector_store,
        retrieval_k=8,
        rrf_k=60,
        index_state=None,
    ):
        self.vector_store = vector_store
        self.retrieval_k = retrieval_k
        self.rrf_k = rrf_k
        self.documents = []
        self.bm25_index = None
        self.index_state = index_state
        self.indexed_revision = None

    @staticmethod
    def tokenize(text):
        """Normalize text for keyword-based retrieval."""
        return re.findall(r"\w+", text.casefold())

    @staticmethod
    def document_key(document):
        """Create a stable identity using content and metadata."""
        payload = json.dumps(
            {
                "content": document.page_content,
                "metadata": document.metadata,
            },
            sort_keys=True,
            ensure_ascii=False,
            default=str,
        )

        return hashlib.sha256(
            payload.encode("utf-8")
        ).hexdigest()

    def refresh_index(self):
        """Build and publish a consistent BM25 snapshot."""

        with INDEX_LOCK:

            if self.index_state is not None:
                self.index_state.require_healthy()

            data = self.vector_store.get(
                include=["documents", "metadatas"]
            )

            texts = data.get("documents") or []
            metadatas = data.get("metadatas") or []

            if len(texts) != len(metadatas):
                raise ValueError(
                    "Incomplete document index snapshot."
                )

            documents = [
                Document(
                    page_content=text,
                    metadata=metadata or {},
                )
                for text, metadata in zip(texts, metadatas)
                if text and self.tokenize(text)
            ]

            bm25_index = None

            if documents:
                tokenized_documents = [
                    self.tokenize(doc.page_content)
                    for doc in documents
                ]

                bm25_index = BM25Okapi(
                    tokenized_documents
                )

            revision = (
                self.index_state.revision
                if self.index_state is not None
                else None
            )

            self.documents = documents
            self.bm25_index = bm25_index
            self.indexed_revision = revision

            return len(documents)

    def ensure_current(self):
        """Refresh outdated sparse indexes before retrieval."""

        with INDEX_LOCK:

            if self.index_state is None:
                return

            self.index_state.require_healthy()

            if self.indexed_revision != self.index_state.revision:
                self.refresh_index()

    def dense_retrieve(self, query, k=None):
        """Retrieve semantically relevant chunks from ChromaDB."""
        with INDEX_LOCK:
            if self.index_state is not None:
                self.index_state.require_healthy()
            k = self.retrieval_k if k is None else k

            results = self.vector_store.similarity_search_with_score(
                query,
                k=k,
            )

            return [
                (document, float(score))
                for document, score in results
            ]

    def sparse_retrieve(self, query, k=None):
        """Retrieve keyword-relevant chunks using BM25."""
        with INDEX_LOCK:
            self.ensure_current()
            k = self.retrieval_k if k is None else k

            if self.bm25_index is None:
                return []

            tokens = self.tokenize(query)

            if not tokens:
                return []

            scores = self.bm25_index.get_scores(tokens)

            ranked_indices = sorted(
                range(len(scores)),
                key=lambda index: scores[index],
                reverse=True,
            )

            results = [
                (self.documents[index], float(scores[index]))
                for index in ranked_indices
                if scores[index] > 0
            ]

            return results[:k]

    def reciprocal_rank_fusion(self, ranked_lists):
        """Combine retrieval rankings without mixing raw scores."""
        fused_scores = {}
        document_map = {}

        for ranked_list in ranked_lists:
            seen = set()

            for rank, (document, _) in enumerate(
                ranked_list,
                start=1,
            ):
                key = self.document_key(document)

                if key in seen:
                    continue

                seen.add(key)
                document_map[key] = document

                fused_scores[key] = (
                    fused_scores.get(key, 0.0)
                    + 1.0 / (self.rrf_k + rank)
                )

        ranked_keys = sorted(
            fused_scores,
            key=fused_scores.get,
            reverse=True,
        )

        return [
            (document_map[key], fused_scores[key])
            for key in ranked_keys
        ]

    def retrieve(self, query, k=None):
        """Execute hybrid retrieval and return fused results."""
        with INDEX_LOCK:
            self.ensure_current()
            k = self.retrieval_k if k is None else k

            dense_results = self.dense_retrieve(query, k=k)
            sparse_results = self.sparse_retrieve(query, k=k)

            hybrid_results = self.reciprocal_rank_fusion(
                [dense_results, sparse_results]
            )

            return hybrid_results[:k]
