
from typing import TypedDict

from langgraph.graph import StateGraph, START, END

from .agents import (
    check_question_ambiguity,
    contextualize_question,
    run_query_analysis,
    grade_retrieval_batch,
    rewrite_query,
    generate_answer,
    correct_answer,
    evaluate_answer,
)

from .context_builder import format_document_context
from .memory import format_chat_history


MAX_RETRIES = 1
MAX_CORRECTION_ATTEMPTS = 1

NO_EVIDENCE_ANSWER = (
    "I don't know based on the provided documents. "
    "The available evidence was insufficient to answer this question."
)


VALIDATION_FAILED_ANSWER = (
    "I couldn't validate a reliable answer using "
    "the retrieved documents. Please rephrase your "
    "question or provide additional supporting documents."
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
    correction_count: int
    retrieval_relevant: bool
    answer_grounded: bool
    clarification_required: bool
    clarification_question: str
    trace: list


def create_agentic_graph(
    llm,
    vector_store,
    retrieval_k=4,
    hybrid_retriever=None,
):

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
        query = run_query_analysis(
            llm,
            state["question"],
        )

        return {
            "search_query": query,
            "trace": state.get("trace", [])
            + ["Query analysis: question analyzed."]
        }

    def retrieve_documents(state):
        query = state["search_query"]

        if hybrid_retriever is not None:
            matches = hybrid_retriever.retrieve(
                query,
                k=retrieval_k,
            )

            retrieval_mode = "Hybrid (Dense + BM25 + RRF)"

        else:
            matches = vector_store.similarity_search_with_score(
                query,
                k=retrieval_k,
            )

            retrieval_mode = "Dense"

        documents = [doc for doc, score in matches]

        return {
            "documents": documents,
            "context": "",
            "sources": [],
            "trace": state.get("trace", [])
            + [
                f"Retrieval [{retrieval_mode}]: "
                f"found {len(documents)} chunks."
            ]
        }

    def grade_documents(state):
        documents = state.get("documents", [])

        # Grade all retrieved chunks in a single LLM call.
        relevant_documents = grade_retrieval_batch(
            llm,
            state["question"],
            documents,
        )

        context_parts = []
        sources = []
        seen = set()
        enriched_count = 0

        for doc in relevant_documents:

            filename = doc.metadata.get(
                "file_name",
                doc.metadata.get("source", "Unknown file"),
            )

            page = doc.metadata.get(
                "page",
                "Unknown page",
            )

            # Build enriched evidence using the shared formatter.
            context_parts.append(
                format_document_context(doc)
            )

            # Retain the retrieved passage source.
            label = f"{filename}, page {page}"

            if label not in seen:
                seen.add(label)
                sources.append(label)

            # Track introductory document context.
            document_context = doc.metadata.get(
                "document_context",
                "",
            )

            context_page = doc.metadata.get(
                "document_context_page"
            )

            if document_context:
                enriched_count += 1

                # Retain the introductory context source page.
                if context_page is not None:
                    context_label = (
                        f"{filename}, page {context_page}"
                    )

                    if context_label not in seen:
                        seen.add(context_label)
                        sources.append(context_label)

        grading_calls = 1 if documents else 0

        return {
            "documents": relevant_documents,
            "context": "\n\n".join(context_parts),
            "sources": sources,
            "retrieval_relevant": bool(relevant_documents),
            "trace": state.get("trace", [])
            + [
                f"Batch retrieval grading: "
                f"{len(relevant_documents)} of "
                f"{len(documents)} chunks passed "
                f"relevance checks using "
                f"{grading_calls} LLM call(s).",

                f"Context enrichment: "
                f"{enriched_count} of "
                f"{len(relevant_documents)} selected chunks "
                f"contain introductory document context."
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

    def correct_response(state):
        correction_count = state.get(
            "correction_count", 0
        ) + 1

        corrected_answer = correct_answer(
            llm,
            state["question"],
            state["context"],
            state["answer"],
        )

        return {
            "answer": corrected_answer,
            "answer_grounded": False,
            "correction_count": correction_count,
            "trace": state.get("trace", [])
            + [
                f"Answer correction: attempt "
                f"{correction_count} of "
                f"{MAX_CORRECTION_ATTEMPTS} completed."
            ],
        }

    def evaluate_response(state):
        grounded = evaluate_answer(
            llm,
            state["question"],
            state["context"],
            state["answer"],
        )

        normalized_answer = " ".join(
            state["answer"].split()
        ).casefold().replace("\u2019", "'")

        recognized_abstentions = {
            "i don't know based on the provided documents.",
            "i don't know based on the provided documents",
            " ".join(
                NO_EVIDENCE_ANSWER.split()
            ).casefold(),
        }

        if (
            grounded
            and normalized_answer in recognized_abstentions
        ):
            return {
                "answer": NO_EVIDENCE_ANSWER,
                "answer_grounded": True,
                "sources": [],
                "trace": state.get("trace", [])
                + [
                    "Answer evaluation: justified abstention accepted.",
                    "Final decision: insufficient evidence.",
                ],
            }

        return {
            "answer_grounded": grounded,
            "trace": state.get("trace", [])
            + [
                "Answer evaluation: "
                + (
                    "supported by retrieved evidence."
                    if grounded
                    else "not sufficiently supported."
                )
            ],
        }

    def decide_after_evaluation(state):
        if state.get("answer_grounded"):
            return "finish"

        if (
            state.get("retrieval_relevant")
            and state.get("context", "").strip()
            and state.get("correction_count", 0)
            < MAX_CORRECTION_ATTEMPTS
        ):
            return "correct"

        return "validation_failed"

    def return_no_evidence(state):
        return {
            "answer": NO_EVIDENCE_ANSWER,
            "sources": [],
            "trace": state.get("trace", [])
            + ["Final decision: insufficient evidence."]
        }

    def return_validation_failed(state):
        return {
            "answer": VALIDATION_FAILED_ANSWER,
            "answer_grounded": False,
            "sources": [],
            "trace": state.get("trace", [])
            + ["Final decision: answer validation failed."]
        }

    workflow = StateGraph(AgentState)

    workflow.add_node(
        "ambiguity_check",
        detect_question_ambiguity,
    )

    workflow.add_node(
        "contextualize",
        contextualize_user_question,
    )

    workflow.add_node("analyze", analyze_question)
    workflow.add_node("retrieve", retrieve_documents)
    workflow.add_node("grade", grade_documents)
    workflow.add_node("rewrite", rewrite_search)
    workflow.add_node("generate", generate_response)
    workflow.add_node("evaluate", evaluate_response)
    workflow.add_node("correct", correct_response)
    workflow.add_node("no_evidence", return_no_evidence)
    workflow.add_node(
        "validation_failed",
        return_validation_failed,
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
    workflow.add_edge("correct", "evaluate")

    workflow.add_conditional_edges(
        "evaluate",
        decide_after_evaluation,
        {
            "finish": END,
            "correct": "correct",
            "validation_failed": "validation_failed",
        },
    )

    workflow.add_edge("no_evidence", END)
    workflow.add_edge("validation_failed", END)

    return workflow.compile()
