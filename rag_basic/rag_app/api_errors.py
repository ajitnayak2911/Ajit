"""Centralized API exception classification for DocuMind."""

from dataclasses import dataclass
import json

import httpx


@dataclass(frozen=True)
class ErrorInfo:
    category: str
    message: str
    status_code: int | None = None


MESSAGES = {
    "DAILY_QUOTA_EXCEEDED": (
        "The Gemini daily API quota has been exhausted. "
        "Please try again after your quota resets."
    ),

    "RATE_LIMITED": (
        "Gemini is receiving too many requests. "
        "Please wait before trying again."
    ),

    "QUOTA_EXCEEDED": (
        "The Gemini API quota or rate limit has been reached. "
        "Please check your API usage limits."
    ),

    "AUTHENTICATION_ERROR": (
        "The Gemini API key is invalid or missing. "
        "Please check your configuration."
    ),

    "PERMISSION_DENIED": (
        "Access to the Gemini API was denied."
    ),

    "INVALID_REQUEST": (
        "The AI service rejected the request."
    ),

    "MODEL_NOT_FOUND": (
        "The configured AI model is unavailable."
    ),

    "RESOURCE_NOT_FOUND": (
        "The requested API resource was not found."
    ),

    "CONTEXT_OVERFLOW": (
        "The request exceeds the model's input limit. "
        "Please reduce the amount of input."
    ),

    "TIMEOUT": (
        "The AI service request timed out. "
        "Please try again."
    ),

    "NETWORK_ERROR": (
        "Unable to connect to the AI service. "
        "Please check your network connection."
    ),

    "SERVICE_UNAVAILABLE": (
        "The AI service is temporarily unavailable. "
        "Please try again later."
    ),

    "INVALID_RESPONSE": (
        "The AI service returned an invalid response. "
        "Please try again."
    ),

    "UNKNOWN_ERROR": (
        "DocuMind could not complete your request. "
        "Please try again or contact the administrator."
    ),
}


def classify_api_error(error: BaseException) -> ErrorInfo:
    """
    Classify an API exception using its status code,
    exception chain and available error details.

    Returns a predefined user-facing message instead
    of exposing raw exception details.
    """

    chain = []
    visited = set()
    current = error

    # Traverse the exception chain safely.
    while current is not None and id(current) not in visited:

        visited.add(id(current))
        chain.append(current)

        if current.__cause__ is not None:
            current = current.__cause__

        elif not current.__suppress_context__:
            current = current.__context__

        else:
            current = None

    # Identify the original HTTP status code.
    status_code = None

    for exc in reversed(chain):

        candidates = [
            getattr(exc, "code", None),
            getattr(exc, "status_code", None),
            getattr(
                getattr(exc, "response", None),
                "status_code",
                None,
            ),
        ]

        for candidate in candidates:

            if (
                type(candidate) is int
                and 400 <= candidate <= 599
            ):
                status_code = candidate
                break

        if status_code is not None:
            break

    # Collect details for classification only.
    # Raw details are not returned to the caller.
    details = []

    for exc in chain:

        details.append(str(exc))

        for attribute in (
            "details",
            "response_json",
        ):

            value = getattr(exc, attribute, None)

            if value is not None:
                details.append(str(value))

    text = " ".join(details).lower()

    def result(category: str) -> ErrorInfo:

        return ErrorInfo(
            category=category,
            message=MESSAGES[category],
            status_code=status_code,
        )

    # Quota and rate-limit errors.
    if status_code == 429:

        if any(
            marker in text
            for marker in (
                "perday",
                "per_day",
                "per day",
                "daily quota",
                "daily limit",
            )
        ):
            return result("DAILY_QUOTA_EXCEEDED")

        if any(
            marker in text
            for marker in (
                "perminute",
                "per_minute",
                "per minute",
                "persecond",
                "per_second",
                "per second",
            )
        ):
            return result("RATE_LIMITED")

        return result("QUOTA_EXCEEDED")

    # Authentication errors.
    if status_code == 401 or (
        status_code in (400, 403)
        and any(
            marker in text
            for marker in (
                "api_key_invalid",
                "api key not valid",
                "invalid api key",
            )
        )
    ):
        return result("AUTHENTICATION_ERROR")

    # Permission errors.
    if status_code == 403:
        return result("PERMISSION_DENIED")

    # Invalid requests and context overflow.
    if status_code == 400:

        if any(
            marker in text
            for marker in (
                "exceeds the maximum number of tokens allowed",
                "token limit",
                "context length exceeded",
            )
        ):
            return result("CONTEXT_OVERFLOW")

        return result("INVALID_REQUEST")

    # Missing model or API resource.
    if status_code == 404:

        if "model" in text and (
            "not found" in text
            or "not supported" in text
        ):
            return result("MODEL_NOT_FOUND")

        return result("RESOURCE_NOT_FOUND")

    # HTTP timeout.
    if status_code == 408:
        return result("TIMEOUT")

    # Temporary server-side failures.
    if status_code in (
        500,
        502,
        503,
        504,
        529,
    ):
        return result("SERVICE_UNAVAILABLE")

    # Python and HTTPX timeout exceptions.
    if any(
        isinstance(
            exc,
            (
                TimeoutError,
                httpx.TimeoutException,
            ),
        )
        for exc in chain
    ):
        return result("TIMEOUT")

    # Python and HTTPX network exceptions.
    if any(
        isinstance(
            exc,
            (
                ConnectionError,
                httpx.NetworkError,
                httpx.RemoteProtocolError,
            ),
        )
        for exc in chain
    ):
        return result("NETWORK_ERROR")

    # Invalid model responses.
    if any(
        isinstance(exc, json.JSONDecodeError)
        or (
            isinstance(exc, ValueError)
            and "batch retrieval grading"
            in str(exc).lower()
        )
        for exc in chain
    ):
        return result("INVALID_RESPONSE")

    # Safe fallback for unrecognized exceptions.
    return result("UNKNOWN_ERROR")