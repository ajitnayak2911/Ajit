
def format_document_context(document, chunk_id=None):
    """
    Format a retrieved document chunk with source,
    page and introductory document context.

    Supports both enriched and legacy document chunks.
    """

    metadata = document.metadata

    filename = metadata.get(
        "file_name",
        metadata.get("source", "Unknown file"),
    )

    page = metadata.get(
        "page",
        "Unknown page",
    )

    document_context = metadata.get(
        "document_context",
        "",
    )

    context_page = metadata.get(
        "document_context_page",
        "Unknown page",
    )

    parts = []

    if chunk_id is not None:
        parts.append(f"[Chunk ID: {chunk_id}]")

    parts.append(
        f"[Source: {filename}, page: {page}]"
    )

    if document_context:
        parts.append(
            f"[Introductory document context, "
            f"page: {context_page}]"
        )

        parts.append(document_context)

        parts.append(
            "Note: Introductory context helps identify "
            "the document subject. It does not establish "
            "that every fact applies to every entity "
            "mentioned in the document."
        )

    parts.append("[Retrieved passage]")

    parts.append(document.page_content)

    return "\n".join(parts)
