
from typing import TypedDict

from langgraph.graph import StateGraph, START, END

from .agents import (
    run_query_analysis,
    grade_retrieval,
    rewrite_query,
    generate_answer,
    evaluate_answer,
)

MAX_RETRIES = 1

NO_EVIDENCE_ANSWER = (
    "I don't know based on the provided documents. "
    "The available evidence was insufficient to answer this question."
)


class AgentState(TypedDict, total=False):
    question: str
    search_query: str
    documents: list
    context: str
    sources: list
    answer: str
    retry_count: int
    retrieval_relevant: bool
    answer_grounded: bool
    trace: list


def create_agentic_graph(llm, vector_store, retrieval_k=4):

    def analyze_question(state):
        query = run_query_analysis(llm, state["question"])

        return {
            "search_query": query,
            "trace": state.get("trace", [])
            + ["Query analysis: question analyzed."]
        }

    def retrieve_documents(state):
        matches = vector_store.similarity_search_with_score(
            state["search_query"],
            k=retrieval_k,
        )

        documents = [doc for doc, score in matches]

        context_parts = []
        sources = []
        seen = set()

        for doc in documents:
            filename = doc.metadata.get(
                "file_name",
                doc.metadata.get("source", "Unknown file"),
            )
            page = doc.metadata.get("page", "Unknown page")

            context_parts.append(
                f"[Source: {filename}, page: {page}]\n"
                f"{doc.page_content}"
            )

            label = f"{filename}, page {page}"

            if label not in seen:
                seen.add(label)
                sources.append(label)

        return {
            "documents": documents,
            "context": "\n\n".join(context_parts),
            "sources": sources,
            "trace": state.get("trace", [])
            + [f"Retrieval: found {len(documents)} chunks."]
        }

    def grade_documents(state):
        context = state.get("context", "")

        relevant = False

        if context:
            relevant = grade_retrieval(
                llm,
                state["question"],
                context,
            )

        return {
            "retrieval_relevant": relevant,
            "trace": state.get("trace", [])
            + [
                "Retrieval grading: "
                + ("relevant evidence found." if relevant
                   else "insufficient evidence.")
            ]
        }

    def decide_after_grading(state):
        if state.get("retrieval_relevant"):
            return "generate"

        if state.get("retry_count", 0) < MAX_RETRIES:
            return "rewrite"

        return "no_evidence"

    def rewrite_search(state):
        query = rewrite_query(
            llm,
            state["question"],
            state["search_query"],
        )

        return {
            "search_query": query,
            "retry_count": state.get("retry_count", 0) + 1,
            "trace": state.get("trace", [])
            + ["Query rewriting: retrying document retrieval."]
        }

    def generate_response(state):
        answer = generate_answer(
            llm,
            state["question"],
            state["context"],
        )

        return {
            "answer": answer,
            "trace": state.get("trace", [])
            + ["Answer generation: response generated."]
        }

    def evaluate_response(state):
        grounded = evaluate_answer(
            llm,
            state["question"],
            state["context"],
            state["answer"],
        )

        return {
            "answer_grounded": grounded,
            "trace": state.get("trace", [])
            + [
                "Answer evaluation: "
                + ("supported by retrieved evidence."
                   if grounded else "not sufficiently supported.")
            ]
        }

    def decide_after_evaluation(state):
        if state.get("answer_grounded"):
            return "finish"

        return "no_evidence"

    def return_no_evidence(state):
        return {
            "answer": NO_EVIDENCE_ANSWER,
            "sources": [],
            "trace": state.get("trace", [])
            + ["Final decision: insufficient evidence."]
        }

    workflow = StateGraph(AgentState)

    workflow.add_node("analyze", analyze_question)
    workflow.add_node("retrieve", retrieve_documents)
    workflow.add_node("grade", grade_documents)
    workflow.add_node("rewrite", rewrite_search)
    workflow.add_node("generate", generate_response)
    workflow.add_node("evaluate", evaluate_response)
    workflow.add_node("no_evidence", return_no_evidence)

    workflow.add_edge(START, "analyze")
    workflow.add_edge("analyze", "retrieve")
    workflow.add_edge("retrieve", "grade")

    workflow.add_conditional_edges(
        "grade",
        decide_after_grading,
        {
            "generate": "generate",
            "rewrite": "rewrite",
            "no_evidence": "no_evidence",
        },
    )

    workflow.add_edge("rewrite", "retrieve")
    workflow.add_edge("generate", "evaluate")

    workflow.add_conditional_edges(
        "evaluate",
        decide_after_evaluation,
        {
            "finish": END,
            "no_evidence": "no_evidence",
        },
    )

    workflow.add_edge("no_evidence", END)

    return workflow.compile()
