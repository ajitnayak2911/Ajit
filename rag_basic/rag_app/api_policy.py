"""Shared Gemini HTTP timeout and retry policy."""

from google.genai.types import (
    HttpOptions,
    HttpRetryOptions,
)


RETRYABLE_HTTP_STATUS_CODES = (
    408,
    500,
    502,
    503,
    504,
    529,
)


def build_http_options(settings) -> HttpOptions:
    """Build a fresh native SDK HTTP policy."""

    return HttpOptions(
        timeout=int(
            settings.api_timeout_seconds * 1000
        ),
        retry_options=HttpRetryOptions(
            attempts=settings.api_max_attempts,
            initial_delay=settings.api_retry_initial_delay,
            max_delay=settings.api_retry_max_delay,
            exp_base=settings.api_retry_exp_base,
            jitter=settings.api_retry_jitter,
            http_status_codes=list(
                RETRYABLE_HTTP_STATUS_CODES
            ),
        ),
    )
