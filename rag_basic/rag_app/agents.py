
from .prompts import (
    QUERY_ANALYSIS_PROMPT,
    RETRIEVAL_GRADING_PROMPT,
    QUERY_REWRITE_PROMPT,
    ANSWER_GENERATION_PROMPT,
    ANSWER_EVALUATION_PROMPT,
    QUESTION_CONTEXTUALIZATION_PROMPT,
    AMBIGUITY_DETECTION_PROMPT,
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


def evaluate_answer(llm, question, context, answer):
    prompt = ANSWER_EVALUATION_PROMPT.format(
        question=question,
        context=context,
        answer=answer,
    )
    result = get_text(llm.invoke(prompt)).upper()
    return result.startswith("YES")


def contextualize_question(llm, question, chat_history):
    if not chat_history or chat_history.strip() == "No previous conversation.":
        return question

    prompt = QUESTION_CONTEXTUALIZATION_PROMPT.format(
        chat_history=chat_history,
        question=question,
    )
    result = get_text(llm.invoke(prompt))
    return result or question


def check_question_ambiguity(llm, question, chat_history):
    if not chat_history or chat_history.strip() == "No previous conversation.":
        return False

    prompt = AMBIGUITY_DETECTION_PROMPT.format(
        chat_history=chat_history,
        question=question,
    )
    result = get_text(llm.invoke(prompt)).strip().upper()
    return result.startswith("AMBIGUOUS")
