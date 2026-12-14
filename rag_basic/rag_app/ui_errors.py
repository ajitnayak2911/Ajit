"""Centralized UI error handling for DocuMind."""

from dataclasses import dataclass

from rag_app.api_errors import classify_api_error

from rag_app.index_state import IndexUnhealthyError

from rag_app.document_indexer import (
    ReplacementRecoveryError,
)

from rag_app.agentic_pipeline import (
    HybridRefreshError,
)


@dataclass(frozen=True)
class UIErrorInfo:

    category: str
    message: str
    severity: str

    stop_indexing: bool = False
    document_committed: bool = False
    requires_admin: bool = False


CONTINUE_INDEXING_CATEGORIES = frozenset({
    "INVALID_REQUEST",
    "CONTEXT_OVERFLOW",
})


def get_exception_chain(error: BaseException):

    chain = []
    visited = set()

    current = error

    while (
        current is not None
        and id(current) not in visited
    ):

        visited.add(id(current))
        chain.append(current)

        if current.__cause__ is not None:

            current = current.__cause__

        elif not current.__suppress_context__:

            current = current.__context__

        else:

            current = None

    return chain


def classify_ui_error(
    error: BaseException,
) -> UIErrorInfo:

    """Return a sanitized UI error and recovery decision."""

    chain = get_exception_chain(error)

    # Recovery failures take precedence over API errors.

    if any(
        isinstance(exc, ReplacementRecoveryError)
        for exc in chain
    ):

        return UIErrorInfo(
            category="REPLACEMENT_RECOVERY_FAILED",
            message=(
                "Document replacement failed and recovery "
                "could not be verified. Administrator "
                "review is required before continuing."
            ),
            severity="error",
            stop_indexing=True,
            document_committed=False,
            requires_admin=True,
        )

    # An unhealthy index must not be used.

    if any(
        isinstance(exc, IndexUnhealthyError)
        for exc in chain
    ):

        return UIErrorInfo(
            category="INDEX_UNHEALTHY",
            message=(
                "The document index is unavailable because "
                "recovery could not be verified. "
                "Administrator review is required."
            ),
            severity="error",
            stop_indexing=True,
            document_committed=False,
            requires_admin=True,
        )

    # Database commit succeeded, but BM25 refresh failed.

    if any(
        isinstance(exc, HybridRefreshError)
        for exc in chain
    ):

        return UIErrorInfo(
            category="HYBRID_REFRESH_FAILED",
            message=(
                "The document was indexed successfully, "
                "but the keyword index could not be "
                "refreshed. Retrieval will attempt to "
                "refresh the keyword index before use. "
                "Do not reindex solely because of "
                "this warning."
            ),
            severity="warning",
            stop_indexing=True,
            document_committed=True,
            requires_admin=False,
        )

    # Reuse the existing centralized API classifier.

    api_error = classify_api_error(error)

    return UIErrorInfo(
        category=api_error.category,
        message=api_error.message,
        severity="error",
        stop_indexing=(
            api_error.category
            not in CONTINUE_INDEXING_CATEGORIES
        ),
        document_committed=False,
        requires_admin=False,
    )
