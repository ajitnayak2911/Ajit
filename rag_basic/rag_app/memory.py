MAX_HISTORY_MESSAGES = 6


def get_recent_history(messages: list) -> list:
    """
    Return recent user and assistant messages
    for conversational context.
    """

    history = []

    for message in messages:
        role = message.get("role")
        content = message.get("content", "").strip()

        if role in ("user", "assistant") and content:
            history.append({
                "role": role,
                "content": content
            })

    return history[-MAX_HISTORY_MESSAGES:]


def format_chat_history(messages: list) -> str:
    """
    Convert conversation messages into readable text
    for the contextualization agent.
    """

    history = get_recent_history(messages)

    if not history:
        return "No previous conversation."

    return "\n".join(
        f"{message['role'].capitalize()}: {message['content']}"
        for message in history
    )