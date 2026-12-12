
from typing import TypedDict

from langgraph.graph import StateGraph, START, END

from .agents import (
    check_question_ambiguity,
    contextualize_question,
    run_query_analysis,
    grade_retrieval,
    rewrite_query,
    generate_answer,
    evaluate_answer,
)

from .memory import format_chat_history

MAX_RETRIES = 1

NO_EVIDENCE_ANSWER = (
    "I don't know based on the provided documents. "
    "The available evidence was insufficient to answer this question."
)


class AgentState(TypedDict, total=False):
    original_question: str
    question: str
    chat_history: list
    search_query: str
    documents: list
    context: str
    sources: list
    answer: str
    retry_count: int
    retrieval_relevant: bool
    answer_grounded: bool
    clarification_required: bool
    clarification_question: str
    trace: list


def create_agentic_graph(llm, vector_store, retrieval_k=4):

    def detect_question_ambiguity(state):
        original_question = state.get(
            "original_question",
            state["question"],
        )

        chat_history = format_chat_history(
            state.get("chat_history", [])
        )

        is_ambiguous = check_question_ambiguity(
            llm,
            original_question,
            chat_history,
        )

        return {
            "clarification_required": is_ambiguous,
            "clarification_question": (
                "Your question could refer to more than one "
                "subject in our conversation. Which subject "
                "are you referring to?"
                if is_ambiguous
                else ""
            ),
            "trace": state.get("trace", [])
            + [
                "Ambiguity detection: "
                + (
                    "clarification required."
                    if is_ambiguous
                    else "question is clear."
                )
            ],
        }

    def decide_after_ambiguity_check(state):
        if state.get("clarification_required"):
            return "clarify"

        return "continue"

    def contextualize_user_question(state):
        original_question = state.get(
            "original_question",
            state["question"],
        )

        chat_history = format_chat_history(
            state.get("chat_history", [])
        )

        resolved_question = contextualize_question(
            llm,
            original_question,
            chat_history,
        )

        return {
            "original_question": original_question,
            "question": resolved_question,
            "trace": state.get("trace", [])
            + [
                "Question contextualization: "
                + (
                    "follow-up question resolved."
                    if resolved_question != original_question
                    else "no contextual changes required."
                )
            ],
        }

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

        return {
            "documents": documents,
            "context": "",
            "sources": [],
            "trace": state.get("trace", [])
            + [f"Retrieval: found {len(documents)} chunks."]
        }

    def grade_documents(state):
        documents = state.get("documents", [])
        relevant_documents = []

        for doc in documents:
            filename = doc.metadata.get(
                "file_name",
                doc.metadata.get("source", "Unknown file"),
            )
            page = doc.metadata.get("page", "Unknown page")
            chunk_context = (
                f"[Source: {filename}, page: {page}]\n"
                f"{doc.page_content}"
            )

            if grade_retrieval(
                llm,
                state["question"],
                chunk_context,
            ):
                relevant_documents.append(doc)

        context_parts = []
        sources = []
        seen = set()

        for doc in relevant_documents:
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
            "documents": relevant_documents,
            "context": "\n\n".join(context_parts),
            "sources": sources,
            "retrieval_relevant": bool(relevant_documents),
            "trace": state.get("trace", [])
            + [
                f"Retrieval grading: {len(relevant_documents)} "
                f"of {len(documents)} chunks passed relevance checks."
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

    workflow.add_node(
        "ambiguity_check",
        detect_question_ambiguity,
    )
    workflow.add_node(
        "contextualize",
        contextualize_user_question,
    )

    workflow.add_edge(START, "ambiguity_check")
    workflow.add_conditional_edges(
        "ambiguity_check",
        decide_after_ambiguity_check,
        {
            "clarify": END,
            "continue": "contextualize",
        },
    )

    workflow.add_edge("contextualize", "analyze")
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
