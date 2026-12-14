
import json

from .context_builder import format_document_context
from .entity_validator import filter_entity_mismatches

from .prompts import (
    QUERY_ANALYSIS_PROMPT,
    RETRIEVAL_GRADING_PROMPT,
    QUERY_REWRITE_PROMPT,
    ANSWER_GENERATION_PROMPT,
    ANSWER_CORRECTION_PROMPT,
    ANSWER_EVALUATION_PROMPT,
    QUESTION_CONTEXTUALIZATION_PROMPT,
    AMBIGUITY_DETECTION_PROMPT,
    BATCH_RETRIEVAL_GRADING_PROMPT,
)


def get_text(response):
    """Convert Gemini response content into plain text."""
    content = response.content

    if isinstance(content, str):
        return content.strip()

    if isinstance(content, list):
        return "\n".join(
            item.get("text", str(item))
            if isinstance(item, dict)
            else str(item)
            for item in content
        ).strip()

    return str(content).strip()


def run_query_analysis(llm, question):
    prompt = QUERY_ANALYSIS_PROMPT.format(
        question=question
    )

    result = get_text(llm.invoke(prompt))

    return result or question


def grade_retrieval(llm, question, context):
    prompt = RETRIEVAL_GRADING_PROMPT.format(
        question=question,
        context=context,
    )

    result = get_text(llm.invoke(prompt)).upper()

    return result.startswith("YES")


def grade_retrieval_batch(llm, question, documents):
    """
    Evaluate multiple document chunks in a single LLM call.

    Include introductory document context to support
    entity-aware relevance grading.

    Return relevant documents while preserving their
    original content, metadata and retrieval order.
    """

    if not documents:
        return []

    context_parts = []

    # Format each chunk with its document-level context.
    for chunk_id, doc in enumerate(documents, start=1):

        formatted_context = format_document_context(
            doc,
            chunk_id=chunk_id,
        )

        context_parts.append(formatted_context)

    context = "\n\n".join(context_parts)

    prompt = BATCH_RETRIEVAL_GRADING_PROMPT.format(
        question=question,
        context=context,
    )

    result = get_text(llm.invoke(prompt)).strip()

    # Handle Markdown code fences if returned by the model.
    if result.startswith("```") and result.endswith("```"):
        lines = result.splitlines()
        result = "\n".join(lines[1:-1]).strip()

    # Parse the JSON response.
    try:
        relevant_ids = json.loads(result)

    except json.JSONDecodeError as error:
        raise ValueError(
            "Batch retrieval grading returned invalid JSON."
        ) from error

    # Validate the response structure.
    if not isinstance(relevant_ids, list):
        raise ValueError(
            "Batch retrieval grading must return a JSON array."
        )

    # Validate all returned chunk IDs.
    if any(
        type(chunk_id) is not int
        or not 1 <= chunk_id <= len(documents)
        for chunk_id in relevant_ids
    ):
        raise ValueError(
            "Batch retrieval grading returned invalid chunk IDs."
        )

    # Remove duplicate IDs.
    selected_ids = set(relevant_ids)

    # Preserve original document order and metadata.
    relevant_documents = [
        doc
        for chunk_id, doc in enumerate(documents, start=1)
        if chunk_id in selected_ids
    ]

    return filter_entity_mismatches(
        question,
        relevant_documents,
    )


def rewrite_query(llm, question, search_query):
    prompt = QUERY_REWRITE_PROMPT.format(
        question=question,
        search_query=search_query,
    )

    result = get_text(llm.invoke(prompt))

    return result or question


def generate_answer(llm, question, context):
    prompt = ANSWER_GENERATION_PROMPT.format(
        question=question,
        context=context,
    )

    return get_text(llm.invoke(prompt))


def correct_answer(llm, question, context, answer):
    """
    Correct a previously rejected answer using
    only the supplied document evidence.
    """

    prompt = ANSWER_CORRECTION_PROMPT.format(
        question=question,
        context=context,
        answer=answer,
    )

    return get_text(llm.invoke(prompt))


def evaluate_answer(llm, question, context, answer):
    prompt = ANSWER_EVALUATION_PROMPT.format(
        question=question,
        context=context,
        answer=answer,
    )

    result = get_text(llm.invoke(prompt)).upper()

    return result.startswith("YES")


def contextualize_question(llm, question, chat_history):
    """
    Convert a conversational follow-up into a standalone question.
    Conversation history is used only for context resolution.
    """

    if not chat_history or chat_history.strip() == "No previous conversation.":
        return question

    prompt = QUESTION_CONTEXTUALIZATION_PROMPT.format(
        chat_history=chat_history,
        question=question,
    )

    result = get_text(llm.invoke(prompt))

    return result or question


def check_question_ambiguity(llm, question, chat_history):
    """
    Check whether a follow-up question has multiple
    plausible subjects in the conversation.
    """

    if not chat_history or chat_history.strip() == "No previous conversation.":
        return False

    prompt = AMBIGUITY_DETECTION_PROMPT.format(
        chat_history=chat_history,
        question=question,
    )

    result = get_text(llm.invoke(prompt)).strip().upper()

    return result.startswith("AMBIGUOUS")
