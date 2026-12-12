
from .pipeline import RAGPipeline
from .agentic_graph import create_agentic_graph


class AgenticRAGPipeline(RAGPipeline):

    def __init__(self, settings):
        super().__init__(settings)

        self.agentic_graph = create_agentic_graph(
            llm=self.llm,
            vector_store=self.vector_store,
            retrieval_k=settings.retrieval_k,
        )

    def ask(
        self,
        question: str,
        chat_history: list | None = None,
    ) -> dict:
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
