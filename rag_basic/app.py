
import streamlit as st
from pathlib import Path

from rag_app.config import get_settings
from rag_app.agentic_pipeline import AgenticRAGPipeline
from rag_app.memory import get_recent_history
from rag_app.ui_errors import classify_ui_error


st.set_page_config(
    page_title="DocuMind - Agentic PDF RAG Assistant",
    page_icon="🧠",
    layout="wide"
)

st.title("DocuMind")
st.caption(
    "An intelligent document assistant powered by Agentic RAG, "
    "LangGraph, Gemini and Chroma. Upload documents, ask questions "
    "and receive evidence-grounded answers."
)


@st.cache_resource
def load_pipeline():
    return AgenticRAGPipeline(get_settings())


try:
    settings = get_settings()
    pipeline = load_pipeline()
except Exception as exc:
    error = classify_ui_error(exc)
    st.error(error.message)
    st.stop()


settings.pdf_dir.mkdir(parents=True, exist_ok=True)

if "indexing_failure_outcome" not in st.session_state:
    st.session_state.indexing_failure_outcome = None


# --------------------------------
# Sidebar: Knowledge Base
# --------------------------------

with st.sidebar:
    st.header("Knowledge Base")

    uploads = st.file_uploader(
        "Upload PDF documents",
        type=["pdf"],
        accept_multiple_files=True
    )

    if uploads and st.button(
        "Save uploaded PDFs",
        use_container_width=True
    ):
        saved = []

        for upload in uploads:
            destination = (
                settings.pdf_dir / Path(upload.name).name
            )
            destination.write_bytes(upload.getbuffer())
            saved.append(destination.name)

        st.success("Saved: " + ", ".join(saved))
        st.rerun()

    pdfs = sorted(settings.pdf_dir.glob("*.pdf"))

    st.write(f"PDFs available: **{len(pdfs)}**")

    for pdf in pdfs:
        st.caption(f"• {pdf.name}")

    if not pipeline.index_state.healthy:
        st.error(
            "The document index is unavailable. "
            "Administrator review is required."
        )

    persisted_outcome = (
        st.session_state.indexing_failure_outcome
    )

    if persisted_outcome and not pipeline.index_state.healthy:

        for severity, message in persisted_outcome:

            if severity == "warning":
                st.warning(message)
            elif severity == "info":
                st.info(message)
            else:
                st.error(message)

    if st.button(
        "Index / Refresh PDFs",
        type="primary",
        use_container_width=True,
        disabled=not pipeline.index_state.healthy
    ):
        if not pdfs:
            st.warning("Upload at least one PDF first.")
        else:
            progress = st.progress(0)
            status = st.empty()

            indexed_chunks = 0
            successful = 0
            committed_with_warnings = 0
            failed_documents = 0
            attempted = 0
            errors = []

            for i, pdf in enumerate(pdfs, start=1):

                attempted += 1
                stop_batch = False

                status.write(
                    f"Processing {pdf.name} ({i}/{len(pdfs)})..."
                )

                try:
                    indexed_chunks += pipeline.index_pdf(pdf)
                    successful += 1

                except Exception as exc:

                    error = classify_ui_error(exc)

                    errors.append((pdf.name, error))

                    if error.document_committed:
                        committed_with_warnings += 1
                    else:
                        failed_documents += 1

                    stop_batch = error.stop_indexing

                progress.progress(i / len(pdfs))

                if stop_batch:
                    break

            status.empty()

            skipped = len(pdfs) - attempted

            for filename, error in errors:

                message = f"{filename}: {error.message}"

                if error.severity == "warning":
                    st.warning(message)
                else:
                    st.error(message)

            summary = (
                f"PDFs: {len(pdfs)} | "
                f"Attempted: {attempted} | "
                f"Successful: {successful} | "
                f"Committed with warnings: "
                f"{committed_with_warnings} | "
                f"Failed: {failed_documents} | "
                f"Skipped: {skipped} | "
                f"Confirmed chunks: {indexed_chunks}"
            )

            if successful == len(pdfs):
                st.success("Indexing completed. " + summary)

            elif successful or committed_with_warnings:
                st.warning(
                    "Indexing completed with issues. "
                    + summary
                )

            else:
                st.error(
                    "Indexing did not complete successfully. "
                    + summary
                )

            if skipped:
                st.info(
                    f"{skipped} remaining PDF(s) "
                    "were not attempted."
                )

            if not pipeline.index_state.healthy:

                persisted_outcome = [
                    (
                        error.severity,
                        f"{filename}: {error.message}",
                    )
                    for filename, error in errors
                ]

                if successful or committed_with_warnings:

                    persisted_outcome.append((
                        "warning",
                        "Indexing completed with issues. "
                        + summary,
                    ))

                else:

                    persisted_outcome.append((
                        "error",
                        "Indexing did not complete successfully. "
                        + summary,
                    ))

                if skipped:

                    persisted_outcome.append((
                        "info",
                        f"{skipped} remaining PDF(s) "
                        "were not attempted.",
                    ))

                st.session_state.indexing_failure_outcome = (
                    persisted_outcome
                )

                st.rerun()

    st.divider()

    st.caption(f"Embedding model: {settings.embedding_model}")
    st.caption(f"Chat model: {settings.chat_model}")
    st.caption("Vector database: data/chroma/")


# --------------------------------
# Session State
# --------------------------------

if "messages" not in st.session_state:
    st.session_state.messages = []

if "pending_question" not in st.session_state:
    st.session_state.pending_question = None


# --------------------------------
# Display Chat History
# --------------------------------

for message in st.session_state.messages:

    with st.chat_message(message["role"]):

        if message.get("is_error"):

            if message.get("error_severity") == "warning":
                st.warning(message["content"])
            else:
                st.error(message["content"])

        else:
            st.markdown(message["content"])

        if message.get("contextualized_question"):
            with st.expander("Question understood as"):
                st.write(message["contextualized_question"])

        if message.get("sources"):
            with st.expander("Sources used"):
                for source in message["sources"]:
                    st.write(f"- {source}")

        if message.get("trace"):
            with st.expander("Agent Execution Trace"):
                for step in message["trace"]:
                    st.write(f"✓ {step}")

                st.write(
                    f"Retrieval retries: "
                    f"{message.get('retry_count', 0)}"
                )


# --------------------------------
# Pending Clarification Indicator
# --------------------------------

if st.session_state.pending_question:
    st.info(
        "DocuMind is waiting for clarification about: "
        + st.session_state.pending_question
    )


# --------------------------------
# Chat Input
# --------------------------------

question = st.chat_input(
    "Ask a question about your indexed PDFs...",
    disabled=not pipeline.index_state.healthy
)


if question:

    # Capture previous conversation BEFORE adding current question.
    context_messages = []

    for previous_message in st.session_state.messages:

        if previous_message.get("is_error"):

            if (
                context_messages
                and context_messages[-1].get("role") == "user"
            ):
                context_messages.pop()

            continue

        context_messages.append(previous_message)

    chat_history = get_recent_history(
        context_messages
    )

    # Check whether the user is answering a clarification request.
    pending_question = st.session_state.pending_question

    if pending_question:

        # Combine the original question with the user's clarification.
        effective_question = (
            f"Original question: {pending_question}\n"
            f"User clarification: {question}\n"
            "Answer the original question using the clarified subject."
        )

        # The combined question is standalone.
        # Avoid rechecking ambiguity against the older conversation.
        effective_chat_history = []

        # Clear the pending question before processing.
        st.session_state.pending_question = None

    else:
        effective_question = question
        effective_chat_history = chat_history

    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):

        with st.spinner(
            "AI agents are analyzing your question..."
        ):

            try:
                result = pipeline.ask(
                    effective_question,
                    chat_history=effective_chat_history
                )

                answer = result.get("answer", "")
                sources = result.get("sources", [])
                trace = result.get("trace", [])
                retry_count = result.get("retry_count", 0)

                clarification_required = result.get(
                    "clarification_required",
                    False
                )

                clarification_question = result.get(
                    "clarification_question",
                    ""
                )

                contextualized_question = result.get(
                    "contextualized_question",
                    effective_question
                )

                # --------------------------------
                # Clarification Required
                # --------------------------------

                if clarification_required:

                    # Save the original question for the next turn.
                    st.session_state.pending_question = (
                        effective_question
                    )

                    answer = clarification_question

                    st.markdown(answer)

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer,
                        "clarification_required": True,
                        "sources": [],
                        "trace": trace,
                        "retry_count": 0
                    })

                # --------------------------------
                # Normal Answer
                # --------------------------------

                else:

                    st.markdown(answer)

                    # Display contextualized question
                    if contextualized_question != question:
                        with st.expander("Question understood as"):
                            st.write(contextualized_question)

                    # Execution Metrics
                    st.subheader("Execution Metrics")

                    col1, col2 = st.columns(2)

                    col1.metric(
                        "Retrieval Retries",
                        retry_count
                    )

                    col2.metric(
                        "Sources Found",
                        len(sources)
                    )

                    # Sources
                    if sources:
                        with st.expander(
                            "Sources Used",
                            expanded=True
                        ):
                            for source in sources:
                                st.write(f"📄 {source}")
                    else:
                        st.info(
                            "No supporting sources were identified."
                        )

                    # Agent Trace
                    with st.expander(
                        "Agent Execution Trace",
                        expanded=True
                    ):
                        for index, step in enumerate(trace, start=1):
                            st.write(f"**{index}.** {step}")

                    # Save conversation
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer,
                        "sources": sources,
                        "trace": trace,
                        "retry_count": retry_count,
                        "contextualized_question": contextualized_question
                    })

            except Exception as exc:

                # Restore the pending question if clarification
                # processing failed, so the user can try again.
                if pending_question:
                    st.session_state.pending_question = (
                        pending_question
                    )

                error = classify_ui_error(exc)

                if error.severity == "warning":
                    st.warning(error.message)
                else:
                    st.error(error.message)

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": error.message,
                    "sources": [],
                    "is_error": True,
                    "error_category": error.category,
                    "error_severity": error.severity
                })

                if not pipeline.index_state.healthy:
                    st.rerun()
