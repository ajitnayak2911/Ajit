# DocuMind ? Agentic RAG Document Assistant

DocuMind is an intelligent document assistant powered by
Agentic Retrieval-Augmented Generation (RAG), LangGraph,
Google Gemini, Chroma and Streamlit.

Upload PDF documents, ask natural-language questions and
receive evidence-grounded answers with source references
and visibility into the agent execution workflow.

## Overview

Traditional document search returns a list of matching
documents. DocuMind retrieves relevant document passages
and uses an agentic workflow to generate, evaluate and,
when necessary, correct an answer.

The application supports multiple PDFs, conversational
follow-up questions, ambiguity detection, hybrid retrieval
and insufficient-evidence handling.

DocuMind is a learning and portfolio project with
locally regression-tested functionality. It is not
presented as an enterprise-ready multi-user service.

## Use Cases

| Use case | Example |
|---|---|
| HR knowledge assistant | Employee leave and policy questions |
| Product support | Warranty and maintenance information |
| IT operations | Incident response and escalation procedures |
| Business intelligence | Revenue and regional performance reports |
| Document comparison | Compare information across multiple PDFs |
| Internal knowledge management | Retrieve information from reference documents |

## Key Features

- Multi-document PDF ingestion and text extraction.
- Overlapping document chunking.
- Persistent Chroma vector storage.
- Gemini-powered embeddings and answer generation.
- Hybrid retrieval combining dense search and BM25.
- Reciprocal rank fusion for retrieval results.
- LangGraph-based agentic orchestration.
- Conversation memory with up to six recent messages.
- Follow-up question contextualization.
- Ambiguity detection and clarification handling.
- Batch retrieval relevance grading.
- Bounded query rewriting and retrieval retry.
- Document-level context enrichment.
- Conservative product-model mismatch filtering.
- Evidence-grounded answer generation.
- Answer evaluation and bounded correction.
- Insufficient-evidence and validation-failure responses.
- Document replacement with verification and rollback.
- Process-local index revision and health management.
- Configurable API timeout and retry policy.
- Centralized API and UI error classification.
- Source references, execution metrics and agent traces.

## System Architecture

```mermaid
flowchart TD
    U[User] --> UI[Streamlit Interface]
    UI --> P[Agentic RAG Pipeline]
    P --> G[LangGraph Workflow]
    G --> H[Hybrid Retriever]
    H --> D[Dense Vector Retrieval]
    H --> B[BM25 Sparse Retrieval]
    D --> C[(Chroma Vector Database)]
    D --> R[Reciprocal Rank Fusion]
    B --> R
    R --> G
    G --> L[Gemini Chat Model]
    G --> UI
    UI --> A[Answer and Source References]
```

### Document Ingestion

```mermaid
flowchart TD
    PDF[PDF Documents] --> E[Text Extraction]
    E --> N[Currency Normalization]
    N --> M[Document Context Metadata]
    M --> S[Overlapping Text Chunks]
    S --> V[Gemini Embeddings]
    V --> I[Verified Document Replacement]
    I --> C[(Chroma)]
    C --> B[BM25 Index Refresh]
```

## Agentic Execution Workflow

```mermaid
flowchart TD
    START([Start]) --> A[Ambiguity Check]
    A -->|Clarification required| Q[Request Clarification]
    Q --> END1([End])
    A -->|Continue| C[Contextualize Question]
    C --> N[Analyze Question]
    N --> R[Hybrid Retrieval]
    R --> G[Grade Evidence]
    G -->|Relevant| GEN[Generate Answer]
    G -->|Retry available| W[Rewrite Search Query]
    W --> R
    G -->|Insufficient evidence| NE[Return No Evidence]
    NE --> END2([End])
    GEN --> E[Evaluate Answer]
    E -->|Supported| F[Final Answer]
    E -->|Correction available| COR[Correct Answer]
    COR --> E
    E -->|Validation unsuccessful| VF[Validation Failed]
    VF --> END3([End])
    F --> END4([End])
```

The graph contains eleven processing nodes.

| Execution setting | Value |
|---|---:|
| Maximum retrieval rewrites | 1 |
| Maximum answer correction attempts | 1 |
| Maximum recent history messages | 6 |
| Regression-tested retrieval K | 8 |
| Configured chunk size | 1000 |
| Configured chunk overlap | 200 |

Retrieval and answer-correction limits are separate from
the HTTP retry policy used for Gemini API requests.

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| User interface | Streamlit |
| Agent orchestration | LangGraph |
| LLM integration | LangChain and Google Gemini |
| Embeddings | Gemini embedding model |
| Vector database | Chroma |
| Sparse retrieval | BM25 |
| Retrieval fusion | Reciprocal rank fusion |
| PDF processing | pypdf |
| Text splitting | LangChain text splitters |
| Environment configuration | python-dotenv |
| HTTP integration | HTTPX and Google GenAI SDK |

## Prerequisites

The locally regression-tested environment uses:

- Windows
- Python 3.13.7
- Streamlit 1.68.0
- LangGraph 1.3.3
- ChromaDB 1.5.9
- A Google AI API key with access to the configured models
- Internet connectivity for Gemini API requests

Fresh installation and Linux compatibility have not yet
been independently validated for this enhanced version.

## Installation

Open the existing project directory in PowerShell.

Create a virtual environment if one does not already exist:

```powershell
py -3.13 -m venv venv
```

Activate the environment:

```powershell
.\venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use a process-scoped
execution policy only when permitted by your organization:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

Install the direct dependencies in a new environment:

```powershell
python -m pip install -r requirements.txt
python -m pip check
```

The existing working environment does not need to be
reinstalled merely to update the documentation.

### Dependency Management

- requirements.txt contains thirteen pinned direct dependencies.
- requirements-lock.txt records 127 installed distributions,
  excluding pip, from the tested Windows environment.
- The environment snapshot is not a portable or
  artifact-hash-verified dependency lock.
- Model availability and package compatibility should be
  checked when preparing a new environment.

## Environment Configuration

Copy the configuration template if .env does not exist:

```powershell
if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}
```

Open .env and replace the API key placeholder with your
Google AI API key.

Never publish the actual .env file.

### Configuration Reference

| Variable | Template value |
|---|---|
| GOOGLE_API_KEY | Your private API key |
| EMBEDDING_MODEL | gemini-embedding-001 |
| CHAT_MODEL | gemini-3.5-flash-lite |
| CHUNK_SIZE | 1000 |
| CHUNK_OVERLAP | 200 |
| RETRIEVAL_K | 8 |
| PDF_DIR | data/pdfs |
| VECTOR_DB_DIR | data/chroma |
| COLLECTION_NAME | pdf_knowledge_base |
| API_TIMEOUT_SECONDS | 30 |
| API_MAX_ATTEMPTS | 2 |
| API_RETRY_INITIAL_DELAY | 1.0 |
| API_RETRY_MAX_DELAY | 5.0 |
| API_RETRY_EXP_BASE | 2.0 |
| API_RETRY_JITTER | 0.5 |

These values describe the regression-tested configuration
template. They are not a guarantee of model availability
or universal compatibility.

Changing the embedding model may require rebuilding the
vector index. Do not mix incompatible embedding spaces.

## Running the Application

```powershell
python -m streamlit run app.py
```

For a local-only listener:

```powershell
python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

Open the local URL printed by Streamlit.

## Uploading and Indexing Documents

1. Open the Knowledge Base sidebar.
2. Select Upload PDF documents.
3. Choose one or more text-based PDFs.
4. Click Save uploaded PDFs.
5. Click Index / Refresh PDFs.
6. Review the indexing result.
7. Ask a question about the indexed documents.

Alternatively, place approved PDFs in data/pdfs/ before
indexing.

The Chroma database persists locally in data/chroma/.

Scanned or image-only PDFs are not OCR-processed.

Saving a PDF and indexing it are separate operations.
Saving a replacement PDF does not automatically establish
that the corresponding index has been updated successfully.

## Example Questions

The following examples were used with local test documents.
The documents are not included automatically in a Git
checkout.

| Scenario | Example question |
|---|---|
| Direct retrieval | What is the warranty period for AeroBrew X2? |
| Business report | What is Northstar's Q2 revenue? |
| Incident response | What is the initial response target for a SEV-1 incident? |
| HR policy | What is the annual earned leave entitlement? |
| Cross-document comparison | Compare the maintenance interval of AeroBrew X2 with the post-incident review deadline in CloudDesk. |
| Follow-up question | What does it exclude? |
| Ambiguous reference | What is its policy? |
| Unsupported information | What is the CEO's name of Northstar Office Supplies? |

Follow-up and ambiguity examples depend on the preceding
conversation.

## Conversation Memory and Clarification

DocuMind uses recent conversation messages to help
contextualize follow-up questions.

When ambiguity is detected, the current graph execution
ends with a clarification request. The Streamlit interface
retains the pending question and reconstructs it using
the user's subsequent clarification.

Conversation memory is not a durable cross-session
memory database.

Ambiguity detection is not guaranteed to resolve every
possible reference or mixed-intent question.

## Evidence and Answer Validation

Retrieved passages are graded for relevance and enriched
with document context before answer generation.

The generated answer is evaluated against the available
evidence. A bounded correction attempt may be used when
validation is unsuccessful.

If sufficient evidence cannot be retrieved, DocuMind can
return:

> I don't know based on the provided documents. The available evidence was insufficient to answer this question.

If answer validation remains unsuccessful, it can return:

> I couldn't validate a reliable answer using the retrieved documents. Please rephrase your question or provide additional supporting documents.

Source references support verification but do not establish
that every answer is correct. The Sources Used panel may
include retrieved pages that were not explicitly cited in
the generated answer.

## Safe Document Replacement

Document replacement includes:

- Capturing existing document records.
- Generating and validating replacement embeddings.
- Staging replacement records.
- Verifying staged records before removing old records.
- Verifying the resulting document records.
- Attempting rollback when replacement fails.
- Marking the index unhealthy if recovery fails.

Successful replacement updates the process-local index
revision. The hybrid retriever refreshes its sparse index
to reflect committed changes.

This workflow is not an atomic database transaction and
does not provide durable crash recovery.

## API Reliability and Error Handling

Gemini requests use a configurable HTTP timeout and
bounded retry policy for selected transient failures.

Centralized error classification supports user-facing
messages for API failures and indexing problems.

An unhealthy index can disable indexing and chat actions
until appropriate recovery is performed.

The configured API attempt limit does not represent a
global limit on every HTTP request in an agentic workflow.

## Project Structure

```text
DocuMind/
    app.py
    README.md
    requirements.txt
    requirements-lock.txt
    .env.example
    .gitignore

    rag_app/
        __init__.py
        agentic_graph.py
        agentic_pipeline.py
        agents.py
        api_errors.py
        api_policy.py
        chunker.py
        config.py
        context_builder.py
        document_indexer.py
        document_loader.py
        embeddings.py
        entity_validator.py
        hybrid_retriever.py
        index_state.py
        memory.py
        pipeline.py
        prompts.py
        ui_errors.py
        vector_store.py

    data/
        pdfs/
        chroma/
        backups/
```

The root name above is illustrative. Local runtime
directories may not be present in a Git checkout.

## Module Responsibilities

| Module | Responsibility |
|---|---|
| app.py | Streamlit interface and session handling |
| agentic_graph.py | Agentic workflow and conditional routing |
| agentic_pipeline.py | Agentic execution and hybrid synchronization |
| agents.py | Agent operations and model interactions |
| api_errors.py | API exception classification |
| api_policy.py | Gemini HTTP configuration |
| chunker.py | Overlapping document chunks |
| config.py | Application configuration |
| context_builder.py | Document context formatting |
| document_indexer.py | Verified replacement and rollback |
| document_loader.py | PDF extraction and normalization |
| embeddings.py | Configurable Gemini embeddings |
| entity_validator.py | Conservative product-model validation |
| hybrid_retriever.py | Dense and sparse retrieval with rank fusion |
| index_state.py | Process-local index revision and health |
| memory.py | Recent conversation history |
| pipeline.py | Base RAG and document indexing pipeline |
| prompts.py | Agent prompts |
| ui_errors.py | UI error classification |
| vector_store.py | Embedding and vector store construction |

## Security and Data Privacy

- Keep API keys outside source control.
- Do not publish private PDFs, vector databases or backups.
- Review Git exclusions before committing files.
- Document text is sent to Gemini during embedding.
- Questions, relevant context and other prompt information
  may be sent to Gemini during agent execution.
- Use only documents authorized for external API processing.
- Review applicable organizational policies and provider terms.
- The application is not a substitute for authentication,
  authorization or enterprise data governance controls.

## Testing and Validation

The enhanced application has undergone local automated,
live API and browser regression testing.

| Validation area | Accepted result |
|---|---:|
| Live regression scenarios | 10/10 |
| Scenario assertions | 549/549 |
| Browser validation milestones | 8/8 |
| Production Python source files | 21/21 |
| Post-cleanup integrity assertions | 154/154 |

The scenario assertion total includes 548 live assertions
and one corrected offline assertion.

The local regression database contained 51 indexed chunks
across four PDF documents. Stored embeddings were verified
with 3072 dimensions.

These results describe the tested local configuration.
They are not code coverage measurements, production
availability guarantees or cloud deployment certification.

## Troubleshooting

| Issue | Suggested action |
|---|---|
| Missing API key | Verify .env and GOOGLE_API_KEY |
| Model unavailable | Verify configured model access |
| API quota exceeded | Review provider quota and usage limits |
| No extractable text | Use a text-based PDF |
| No relevant evidence | Verify document indexing and question scope |
| Ambiguous question | Identify the intended document or subject |
| Embedding mismatch | Review embedding configuration and index compatibility |
| Index unhealthy | Stop indexing and investigate recovery before restarting |
| Dependency conflict | Run python -m pip check |

Do not delete the vector database as a first troubleshooting
step. Preserve a recovery copy before destructive operations.

## Backup and Recovery

Local development and historical recovery backups are
stored under data/backups/.

Development archives preserve original relative paths,
file sizes and SHA-256 fingerprints in an archive manifest.

Backup integrity verification does not establish that
every historical source version can be restored into a
working application.

## Known Limitations

- Retrieval and generated answers can be incomplete or incorrect.
- Image-only PDFs require external OCR.
- Conversation history is limited and not durably persisted.
- Certain mixed-intent and ambiguity edge cases remain.
- Index health and synchronization are process-local.
- Document replacement is not an atomic transaction.
- Durable crash recovery is not implemented.
- PDF upload can overwrite an existing source file directly.
- Retrieved source pages may exceed explicitly cited pages.
- A historical Chroma foreign-key discrepancy remains documented.
- Fresh-install and Linux compatibility remain unverified.
- The enhanced cloud deployment requires separate verification.

## Deployment Considerations

DocuMind has an existing GitHub and Streamlit deployment,
as reported by the project owner.

The locally validated enhanced version has not yet been
independently reconciled with that deployed revision.

An existing deployment should be retained rather than
creating a duplicate repository or application.

Before publishing an update, verify the repository,
branch, application entry point, dependency installation,
secret configuration and runtime storage behaviour.

Local PDFs and vector database files are excluded from
Git. A fresh deployment therefore requires an appropriate
document ingestion and indexing workflow.

## Additional Documentation

Detailed architecture, regression testing and maintenance
documentation are planned as separate project documents.
