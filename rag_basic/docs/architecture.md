# DocuMind Technical Architecture

This document describes the locally regression-tested
DocuMind implementation.

For installation and usage, see [README](../README.md).

## 1. Architecture Overview

DocuMind is a modular Python application that combines
document ingestion, hybrid retrieval and LangGraph-based
agentic answer processing through a Streamlit interface.

Its components operate within a shared application process.
The logical layers are not independently deployed services.

```mermaid
flowchart TD
    U[User] --> UI[Streamlit]
    UI --> AP[AgenticRAGPipeline]
    AP --> G[LangGraph]
    G --> AG[Agent Operations]
    G --> HR[Hybrid Retriever]
    HR --> D[Dense Retrieval]
    HR --> B[BM25]
    D --> DB[(Chroma)]
    D --> RRF[Rank Fusion]
    B --> RRF
    RRF --> G
    AG --> LLM[Gemini Chat API]
    D --> EMB[Gemini Embedding API]
    G --> UI
    AP --> S[Index State]
    HR --> S
```

## 2. Component Responsibilities

| Module | Technical responsibility |
|---|---|
| app.py | Streamlit interface and session orchestration |
| rag_app/__init__.py | Python package marker |
| agentic_graph.py | AgentState and conditional graph execution |
| agentic_pipeline.py | Agentic pipeline and hybrid synchronization |
| agents.py | Model interactions and evidence processing |
| api_errors.py | API exception classification |
| api_policy.py | Native Gemini HTTP policy |
| chunker.py | Recursive overlapping text splitting |
| config.py | Settings and environment configuration |
| context_builder.py | Document context formatting |
| document_indexer.py | Verified replacement and recovery |
| document_loader.py | PDF extraction and normalization |
| embeddings.py | Configurable embedding HTTP options |
| entity_validator.py | Conservative model identity validation |
| hybrid_retriever.py | Dense, sparse and fused retrieval |
| index_state.py | Process-local synchronization and health |
| memory.py | Recent conversation history |
| pipeline.py | Base pipeline and document indexing |
| prompts.py | Agent instructions and response constraints |
| ui_errors.py | UI-facing error classification |
| vector_store.py | Embedding and Chroma construction |

## 3. Configuration Architecture

The Settings object is populated by get_settings().

The environment template contains fifteen configuration
parameters covering credentials, models, chunking,
retrieval, storage and HTTP reliability.

The regression-tested template uses:

| Setting | Value |
|---|---|
| Embedding model | gemini-embedding-001 |
| Chat model | gemini-3.5-flash-lite |
| Chunk size | 1000 |
| Chunk overlap | 200 |
| Retrieval K | 8 |
| PDF directory | data/pdfs |
| Vector database directory | data/chroma |
| Collection | pdf_knowledge_base |

The template retrieval setting is distinct from fallback
defaults in individual functions.

API credentials are not part of this document.

## 4. Document Ingestion

```mermaid
flowchart TD
    P[PDF File] --> E[Page Text Extraction]
    E --> N[Currency Normalization]
    N --> C[Document Context Metadata]
    C --> S[Recursive Text Splitting]
    S --> V[Embedding Generation]
    V --> I[Verified Replacement]
    I --> DB[(Chroma)]
    DB --> B[BM25 Refresh]
```

### 4.1 PDF extraction

document_loader.py uses pypdf to extract page text.

Currency normalization handles supported extraction
artifacts using document evidence and contextual patterns.

Document-level context is extracted from an introductory
nonempty page and retained as metadata.

Image-only PDFs are not OCR-processed.

### 4.2 Chunking

chunker.py uses RecursiveCharacterTextSplitter.

The tested configuration uses a chunk size of 1000
and an overlap of 200.

Source metadata is retained with the resulting chunks.

### 4.3 Metadata

The regression-tested collection contains metadata fields
including:

- source
- file_name
- page
- document_context
- document_context_page

Page metadata is zero-based internally. User-facing
references use human-readable page numbering.

Document context is retained as metadata and can be
included during evidence processing. This does not mean
that every stored embedding incorporates that context.

## 5. Embeddings and Vector Storage

vector_store.py constructs the Gemini embedding provider
and persistent Chroma vector store.

ConfigurableEmbeddings extends the Gemini embedding
integration to apply native SDK HTTP options.

The regression-tested collection contained 51 chunks
across four documents with 3072-dimensional embeddings.

These dimensions describe the observed test configuration,
not a universal embedding-model requirement.

The replacement adapter validates embedding compatibility
against available collection records.

## 6. Hybrid Retrieval

HybridRetriever combines dense and sparse retrieval.

Its constructor accepts retrieval_k, rrf_k and an optional
shared index state.

Default rrf_k is 60.

### 6.1 Dense retrieval

dense_retrieve() calls Chroma similarity_search_with_score()
and returns documents with floating-point scores.

The retrieval limit is supplied by the caller or inherited
from the configured retrieval setting.

### 6.2 Sparse retrieval

refresh_index() reads stored documents and metadata.

It verifies that document and metadata counts match,
filters unusable text and builds a BM25Okapi index.

Tokenization uses casefold() followed by the regular
expression matching word-character sequences.

sparse_retrieve() scores query tokens, sorts results by
descending score and retains only positive-score results.

An empty sparse index or empty tokenized query returns
no sparse results.

### 6.3 Document identity

document_key() creates a SHA-256 fingerprint of a
deterministically serialized JSON payload containing
document content and metadata.

This identity is used for retrieval fusion.

### 6.4 Reciprocal rank fusion

The fusion score for a document is:

    RRF(d) = sum(1 / (rrf_k + rank_i(d)))

Rank positions start at one.

Duplicate identities within each individual ranking are
counted only once.

Dense and sparse raw scores are not directly combined.

Fused results are sorted by descending fusion score and
truncated to the requested retrieval limit.

### 6.5 Index consistency

The retriever stores the revision associated with its
BM25 snapshot.

ensure_current() refreshes the snapshot when the shared
index revision differs from its indexed revision.

The snapshot is constructed before its fields are
published under the shared process-local lock.

## 7. Agentic Pipeline

AgenticRAGPipeline extends RAGPipeline.

The default agentic pipeline enables hybrid retrieval.

The pipeline coordinates index health checks, retrieval,
graph invocation and structured response data.

The base RAGPipeline remains part of the implementation.

## 8. AgentState

The graph uses a TypedDict with total=False.

| Field | Type | Purpose |
|---|---|---|
| original_question | str | Original user input |
| question | str | Current contextualized question |
| chat_history | list | Conversation context |
| search_query | str | Retrieval query |
| documents | list | Retrieved document evidence |
| context | str | Formatted evidence |
| sources | list | Source references |
| answer | str | Generated or terminal response |
| retry_count | int | Retrieval rewrite count |
| correction_count | int | Answer correction count |
| retrieval_relevant | bool | Evidence relevance result |
| answer_grounded | bool | Answer validation result |
| clarification_required | bool | Clarification indicator |
| clarification_question | str | Clarification request |
| trace | list | Execution trace |

The state contains fifteen declared fields.

## 9. LangGraph Execution

```mermaid
flowchart TD
    START([Start]) --> A[ambiguity_check]
    A -->|clarify| END1([End])
    A -->|continue| C[contextualize]
    C --> N[analyze]
    N --> R[retrieve]
    R --> G[grade]
    G -->|generate| GEN[generate]
    G -->|rewrite| W[rewrite]
    W --> R
    G -->|no_evidence| NE[no_evidence]
    NE --> END2([End])
    GEN --> E[evaluate]
    E -->|finish| END3([End])
    E -->|correct| COR[correct]
    COR --> E
    E -->|validation_failed| VF[validation_failed]
    VF --> END4([End])
```

### 9.1 Processing nodes

| Node | Responsibility |
|---|---|
| ambiguity_check | Determine whether clarification is required |
| contextualize | Resolve conversation-dependent references |
| analyze | Prepare the retrieval query |
| retrieve | Retrieve candidate evidence |
| grade | Assess retrieved evidence |
| rewrite | Rewrite an unsuccessful retrieval query |
| generate | Generate an answer from evidence |
| evaluate | Assess answer grounding |
| correct | Attempt answer correction |
| no_evidence | Return insufficient-evidence response |
| validation_failed | Return answer-validation failure response |

There are eleven processing nodes.

### 9.2 Conditional routing

The ambiguity decision either terminates the current
execution for clarification or continues to contextualize.

The grading decision routes to generation, rewriting
or the insufficient-evidence terminal node.

The evaluation decision terminates successfully,
routes to correction or returns validation failure.

MAX_RETRIES is 1.

MAX_CORRECTION_ATTEMPTS is 1.

These graph limits are separate from HTTP retry settings.

## 10. Conversation Memory

memory.py provides get_recent_history() and
format_chat_history().

MAX_HISTORY_MESSAGES is 6.

Recent conversation context supports follow-up
question interpretation.

Ambiguity detection can request clarification instead
of retrieving evidence immediately.

The UI retains the pending question and reconstructs
the effective request after user clarification.

The clarification workflow is not a persistent
LangGraph checkpoint or durable conversation database.

## 11. Evidence Processing

Agent operations include query analysis, batch retrieval
grading, query rewriting, answer generation, answer
evaluation and correction.

context_builder.py formats document-level context and
retrieved passage information.

entity_validator.py provides conservative product-model
identity checks and mismatch filtering.

Entity validation is heuristic and does not establish
universal entity-resolution accuracy.

The source panel can contain retrieved pages beyond
those explicitly cited in the generated answer.

## 12. Safe Document Replacement

```mermaid
flowchart TD
    A[Validate Chunks] --> B[Capture Old Records]
    B --> C[Generate Embeddings]
    C --> D[Validate Vectors]
    D --> E[Generate New IDs]
    E --> F[Stage New Records]
    F --> G[Verify Staged and Old Records]
    G --> H[Delete Old Records]
    H --> I[Verify Final Records]
    I --> J[Return Chunk Count]
    F -->|Exception| R[Attempt Rollback]
    G -->|Exception| R
    H -->|Exception| R
    I -->|Exception| R
    R -->|Verified| O[Raise Original Error]
    R -->|Recovery Failed| X[ReplacementRecoveryError]
```

### 12.1 Validation

safe_replace() rejects empty replacement chunks,
empty text and source metadata mismatches.

It captures existing records before generating
replacement embeddings.

It validates embedding count, shape, finiteness and
dimension consistency.

Vectors are normalized to float32 for replacement.

New UUID-based record identifiers are checked for
collisions before staging.

### 12.2 Replacement

The implementation stages replacement records and
verifies them before deleting existing records.

It also verifies that the old records have not changed
during staging.

Final records for the source must match the intended
replacement records.

### 12.3 Recovery

If a replacement operation raises an exception,
the implementation attempts to upsert the original
records and remove the staged records.

Recovery is verified against the original record set.

If recovery cannot be verified, ReplacementRecoveryError
is raised.

This is not an atomic transaction and does not implement
durable crash recovery.

### 12.4 Collection adapters

BatchCollection divides collection operations according
to the maximum batch size reported by the Chroma client.

DimensionCheckedEmbeddings provides additional collection
embedding compatibility checks.

replace_document() constructs these adapters before
calling safe_replace().

The implementation accesses Chroma integration internals,
including _collection and _client. Dependency upgrades
therefore require compatibility verification.

## 13. Index Synchronization and Health

INDEX_LOCK is a process-local threading.RLock.

The shared state registry is keyed by the resolved
database path and collection name.

Each new IndexState begins with revision 0 and healthy True.

mark_committed() checks health and increments the revision.

mark_unhealthy() sets the health flag to False.

require_healthy() raises IndexUnhealthyError when the
index is marked unhealthy.

The agentic pipeline and retriever coordinate through
the shared lock and index state.

The state is not a durable health journal. Restarting
the process does not establish that a damaged index
has been repaired.

Independent processes and external database writers
are not coordinated by this process-local lock.

## 14. Gemini API Reliability

api_policy.py constructs native HttpOptions and
HttpRetryOptions.

| Configuration | Template value |
|---|---:|
| API_TIMEOUT_SECONDS | 30 |
| API_MAX_ATTEMPTS | 2 |
| API_RETRY_INITIAL_DELAY | 1.0 |
| API_RETRY_MAX_DELAY | 5.0 |
| API_RETRY_EXP_BASE | 2.0 |
| API_RETRY_JITTER | 0.5 |

The timeout is converted from seconds to milliseconds
when constructing HttpOptions.

RETRYABLE_HTTP_STATUS_CODES contains:

    408, 500, 502, 503, 504, 529

The configured retry list does not include HTTP 429.

The attempt limit applies to the native HTTP policy.
It is not a global request budget for an agentic question.

api_errors.py classifies API exceptions for application
error handling.

## 15. Streamlit UI Architecture

app.py provides the document upload, save, indexing
and conversational question interface.

The pipeline is loaded through a cached resource.

Session state retains conversation messages and
pending clarification information.

The UI exposes source references, question
contextualization, execution metrics and agent traces.

ui_errors.py classifies API and index-related exceptions.

The UI can disable indexing and chat when the index
is marked unhealthy.

A committed document replacement followed by a hybrid
refresh failure is distinguished from an unverified
replacement recovery.

Saving uploaded PDFs is separate from indexing.

## 16. Security and Data Boundaries

The application reads private API credentials from
its configured environment.

Document text is sent to Gemini for embedding.

Questions, conversation context and retrieved evidence
may be sent to Gemini during agent operations.

Private PDFs, local databases, environment secrets
and recovery backups should remain outside Git.

The application does not establish enterprise-grade
authentication, authorization or tenant isolation.

## 17. Architectural Limitations

- Retrieval and answer validation are not guarantees
  of factual correctness.
- Conversation memory is bounded and process/session
  dependent.
- Ambiguity detection has known edge cases.
- Entity validation uses conservative heuristics.
- BM25 refresh reads the available collection snapshot.
- Index synchronization is process-local.
- Index health is not durably persisted.
- Document replacement is not atomic.
- Durable crash recovery is not implemented.
- Direct PDF upload can overwrite an existing source file.
- Retrieved source references may exceed answer citations.
- A historical Chroma foreign-key discrepancy remains.
- Chroma internal integration attributes require
  compatibility checks when dependencies change.
- Fresh-install and Linux compatibility remain unverified.
- The enhanced cloud deployment revision remains unverified.

## 18. Validation Boundaries

The architecture is supported by local source inspection
and previously accepted regression evidence.

The local test collection contained 51 chunks across
four documents with 3072-dimensional embeddings.

Ten live regression scenarios and eight browser
validation milestones were accepted.

These results do not establish exhaustive code coverage,
universal answer accuracy or cloud deployment readiness.
