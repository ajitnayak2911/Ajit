# PDF RAG Assistant

A Streamlit app for indexing PDF documents and asking questions grounded in their contents. It uses Google Gemini for embeddings and answers, and Chroma for vector search.

## Deploy on Streamlit Community Cloud

1. In Streamlit Community Cloud, choose **Create app** and select this repository and branch.
2. Set **Main file path** to `rag_basic/app.py`.
3. In the app's **Advanced settings → Secrets**, add:

   ```toml
   GOOGLE_API_KEY = "your-google-ai-api-key"
   ```

4. Deploy. The dependencies are in `rag_basic/requirements.txt`.
5. In the app, upload one or more PDFs in the sidebar and click **Index / refresh PDFs**.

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
4. Retrieves relevant chunks for a question and asks Gemini to answer from that context.
5. Shows the answer with source PDF names and page numbers.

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
│   └── pipeline.py
└── data/
    ├── pdfs/       # Uploaded PDFs (not committed)
    └── chroma/     # Generated vector index (not committed)
```

## Data and API-key handling

- Never commit `.env`, Streamlit `secrets.toml`, or API keys. For Cloud deployment, keep `GOOGLE_API_KEY` in the app's Streamlit secrets.
- PDFs and the generated Chroma database are excluded from Git. Add documents through the app after deployment.
- Streamlit Community Cloud's local filesystem is not durable storage. Uploaded PDFs and the vector index may need to be uploaded and indexed again after an app restart.
- Gemini API calls may incur charges under your Google AI account.
