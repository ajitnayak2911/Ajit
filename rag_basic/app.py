import streamlit as st
from pathlib import Path

from rag_app.config import get_settings
from rag_app.pipeline import RAGPipeline

st.set_page_config(page_title="PDF RAG Assistant", page_icon="📄", layout="wide")
st.title("PDF RAG Assistant")
st.caption("Upload policy or reference PDFs, index them, and ask questions grounded in their content.")

@st.cache_resource
def load_pipeline():
    return RAGPipeline(get_settings())

try:
    pipeline = load_pipeline()
except Exception as exc:
    st.error(f"Could not initialize RAG: {exc}")
    st.stop()

settings = get_settings()
settings.pdf_dir.mkdir(parents=True, exist_ok=True)

with st.sidebar:
    st.header("Knowledge base")
    uploads = st.file_uploader(
        "Add PDF documents",
        type=["pdf"],
        accept_multiple_files=True,
        help="Uploaded PDFs are saved in the project's data/pdfs folder."
    )
    if uploads and st.button("Save uploaded PDFs", use_container_width=True):
        saved = []
        for upload in uploads:
            destination = settings.pdf_dir / Path(upload.name).name
            destination.write_bytes(upload.getbuffer())
            saved.append(destination.name)
        st.success("Saved: " + ", ".join(saved))
        st.rerun()

    pdfs = sorted(settings.pdf_dir.glob("*.pdf"))
    st.write(f"PDFs found: **{len(pdfs)}**")
    if pdfs:
        for pdf in pdfs:
            st.caption(f"• {pdf.name}")

    if st.button("Index / refresh PDFs", type="primary", use_container_width=True):
        if not pdfs:
            st.warning("Add at least one PDF to the data/pdfs folder.")
        else:
            progress = st.progress(0)
            status = st.empty()
            indexed_chunks = 0
            errors = []
            for i, pdf in enumerate(pdfs, start=1):
                status.write(f"Processing {pdf.name} ({i}/{len(pdfs)})...")
                try:
                    indexed_chunks += pipeline.index_pdf(pdf)
                except Exception as exc:
                    errors.append(f"{pdf.name}: {exc}")
                progress.progress(i / len(pdfs))
            status.empty()
            st.success(f"Indexing finished. Chunks added/refreshed: {indexed_chunks}")
            for error in errors:
                st.error(error)

    st.divider()
    st.caption(f"Embedding model: `{settings.embedding_model}`")
    st.caption(f"Chat model: `{settings.chat_model}`")
    st.caption("Vector database is stored locally in `data/chroma/`.")

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("sources"):
            with st.expander("Sources used"):
                for source in message["sources"]:
                    st.write(f"- {source}")

question = st.chat_input("Ask a question about your indexed PDFs...")
if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Searching documents and generating an answer..."):
            try:
                result = pipeline.ask(question)
                answer = result["answer"]
                sources = result["sources"]
                st.markdown(answer)
                if sources:
                    with st.expander("Sources used", expanded=True):
                        for source in sources:
                            st.write(f"- {source}")
                else:
                    st.info("No source documents were retrieved.")
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": answer,
                    "sources": sources
                })
            except Exception as exc:
                error_message = f"RAG request failed: {exc}"
                st.error(error_message)
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": error_message,
                    "sources": []
                })
