# DocuMind — Agentic PDF RAG Assistant

A Streamlit app for indexing PDF documents and asking questions grounded in their contents. It uses LangGraph agents for query analysis, retrieval grading, query rewriting, answer generation, and answer grounding, with Google Gemini and Chroma.

## Deploy on Streamlit Community Cloud

1. In Streamlit Community Cloud, choose **Create app** and select this repository and branch.
2. Set **Main file path** to `rag_basic/app.py`.
3. In the app's **Advanced settings → Secrets**, add:

   ```toml
   GOOGLE_API_KEY = "your-google-ai-api-key"
   ```

4. Deploy. The dependencies are in `rag_basic/requirements.txt`.
5. In the app, upload one or more PDFs in the sidebar and click **Index / Refresh PDFs**.

The app also reads its settings from environment variables. For local development, copy `.env.example` to `.env` and set `GOOGLE_API_KEY`.

## Run locally

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
# Add your Google AI API key to .env, then run:
streamlit run app.py
```

## How it works

1. Extracts text from each PDF page.
2. Splits pages into overlapping text chunks.
3. Embeds and stores chunks in a persistent Chroma database.
4. Analyzes the question, retrieves relevant chunks, and grades the evidence. If needed, it rewrites the search query and retries retrieval.
5. Generates an answer from the retrieved evidence and checks that the answer is grounded in it.
6. Resolves follow-up questions from recent chat history and asks for clarification when a reference is ambiguous.
7. Shows the answer, source PDF names and page numbers, plus the agent execution trace.

Only text-based PDFs are supported; scanned PDFs need OCR before upload. Verify important answers against the source documents.

## Project layout

```text
rag_basic/
├── app.py
├── requirements.txt
├── .env.example
├── rag_app/
│   ├── config.py
│   ├── document_loader.py
│   ├── chunker.py
│   ├── vector_store.py
│   ├── pipeline.py
│   ├── agentic_pipeline.py
│   ├── agentic_graph.py
│   ├── agents.py
│   ├── prompts.py
│   └── memory.py
└── data/
    ├── pdfs/       # Uploaded PDFs (not committed)
    └── chroma/     # Generated vector index (not committed)
```

## Data and API-key handling

- Never commit `.env`, Streamlit `secrets.toml`, or API keys. For Cloud deployment, keep `GOOGLE_API_KEY` in the app's Streamlit secrets.
- PDFs and the generated Chroma database are excluded from Git. Add documents through the app after deployment.
- Streamlit Community Cloud's local filesystem is not durable storage. Uploaded PDFs and the vector index may need to be uploaded and indexed again after an app restart.
- Gemini API calls may incur charges under your Google AI account.
