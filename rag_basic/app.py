
import streamlit as st
from pathlib import Path

from rag_app.config import get_settings
from rag_app.agentic_pipeline import AgenticRAGPipeline
from rag_app.memory import get_recent_history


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
    st.error(f"Could not initialize RAG: {exc}")
    st.stop()


settings.pdf_dir.mkdir(parents=True, exist_ok=True)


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
        width="stretch"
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

    if st.button(
        "Index / Refresh PDFs",
        type="primary",
        width="stretch"
    ):
        if not pdfs:
            st.warning("Upload at least one PDF first.")
        else:
            progress = st.progress(0)
            status = st.empty()

            indexed_chunks = 0
            errors = []

            for i, pdf in enumerate(pdfs, start=1):
                status.write(
                    f"Processing {pdf.name} ({i}/{len(pdfs)})..."
                )

                try:
                    indexed_chunks += pipeline.index_pdf(pdf)
                except Exception as exc:
                    errors.append(f"{pdf.name}: {exc}")

                progress.progress(i / len(pdfs))

            status.empty()

            if errors:
                for error in errors:
                    st.error(error)

            st.success(
                f"Indexing completed. "
                f"Chunks added/refreshed: {indexed_chunks}"
            )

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


if st.session_state.pending_question:
    st.info(
        "DocuMind is waiting for clarification about: "
        + st.session_state.pending_question
    )


# --------------------------------
# Chat Input
# --------------------------------

question = st.chat_input(
    "Ask a question about your indexed PDFs..."
)


if question:

    chat_history = get_recent_history(
        st.session_state.messages
    )
    pending_question = st.session_state.pending_question

    if pending_question:
        effective_question = (
            f"Original question: {pending_question}\n"
            f"User clarification: {question}\n"
            "Answer the original question using the clarified subject."
        )
        effective_chat_history = []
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
                    chat_history=effective_chat_history,
                )

                answer = result.get("answer", "")
                sources = result.get("sources", [])
                trace = result.get("trace", [])
                retry_count = result.get("retry_count", 0)

                clarification_required = result.get(
                    "clarification_required",
                    False,
                )

                clarification_question = result.get(
                    "clarification_question",
                    "",
                )

                contextualized_question = result.get(
                    "contextualized_question",
                    effective_question,
                )

                if clarification_required:
                    st.session_state.pending_question = effective_question
                    answer = clarification_question
                    st.markdown(answer)
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer,
                        "clarification_required": True,
                        "sources": [],
                        "trace": trace,
                        "retry_count": 0,
                    })
                else:
                    st.markdown(answer)

                    if contextualized_question != question:
                        with st.expander("Question understood as"):
                            st.write(contextualized_question)

                    st.subheader("Execution Metrics")
                    col1, col2 = st.columns(2)
                    col1.metric("Retrieval retries", retry_count)
                    col2.metric("Sources found", len(sources))

                    if sources:
                        with st.expander("Sources used", expanded=True):
                            for source in sources:
                                st.write(f"📄 {source}")
                    else:
                        st.info("No supporting sources were identified.")

                    with st.expander("Agent execution trace", expanded=True):
                        for index, step in enumerate(trace, start=1):
                            st.write(f"**{index}.** {step}")

                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer,
                        "sources": sources,
                        "trace": trace,
                        "retry_count": retry_count,
                        "contextualized_question": contextualized_question,
                    })

            except Exception as exc:
                if pending_question:
                    st.session_state.pending_question = pending_question

                error_message = f"RAG request failed: {exc}"

                st.error(error_message)

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": error_message,
                    "sources": []
                })
