# DocuMind Maintenance and Operations Guide

This guide describes maintenance procedures for the
existing DocuMind application.

It complements the [README](../README.md),
[Technical Architecture](architecture.md), and
[Testing and Validation](testing.md).

The procedures are operational guidance, not evidence
that every proposed maintenance action has been executed.

## 1. Purpose and Scope

DocuMind is a modular document question-answering
application using Streamlit, LangGraph, Gemini,
ChromaDB and BM25 hybrid retrieval.

Maintenance should preserve working functionality,
document evidence, configuration integrity and
recoverability.

The primary maintenance objectives are:

- Preserve the existing application and deployment.
- Protect private documents and credentials.
- Maintain dependency compatibility.
- Control external API consumption.
- Detect indexing and retrieval failures.
- Retain verified recovery options.
- Document changes and regression evidence.

This guide does not authorize production changes,
database repair, credential rotation or deployment.

## 2. Maintenance Principles

Use a controlled change process:

1. Inspect the current implementation.
2. Record the existing file inventory and fingerprints.
3. Identify the intended change and affected components.
4. Prepare an isolated candidate where practical.
5. Validate the candidate before integration.
6. Obtain approval for production changes.
7. Integrate only the approved files.
8. Verify the resulting production state.
9. Retain recovery evidence.

Avoid combining unrelated changes.

A successful syntax check is not equivalent to
functional verification.

A successful local regression is not equivalent to
cloud deployment certification.

## 3. Local Environment Maintenance

The recorded regression environment uses:

- Windows.
- Python 3.13.7.
- A project-local virtual environment named venv.
- Thirteen pinned direct dependencies.
- A snapshot of 127 installed package versions,
  excluding pip.

Run the following commands from the project directory
when performing approved local maintenance:

```powershell
.\venv\Scripts\Activate.ps1
python --version
python -m pip --version
python -m pip check
```

These commands inspect the active environment.

Do not install or upgrade packages merely because
a newer version is available.

Fresh-install and Linux compatibility remain unverified.

## 4. Configuration Management

Configuration is represented by the frozen Settings
dataclass in rag_app/config.py.

Use .env.example as the configuration reference.
Keep actual credentials in an approved private
configuration mechanism.

| Configuration | Regression reference |
|---|---|
| GOOGLE_API_KEY | Private credential |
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

The source fallback for RETRIEVAL_K is 4.
The regression-tested configuration uses 8.

Do not assume the template proves the effective
configuration of a running deployment.

Configuration changes may require a controlled
application restart because the pipeline is cached.

## 5. Configuration Validation

The implementation checks that:

- GOOGLE_API_KEY is nonempty.
- CHUNK_SIZE is greater than zero.
- CHUNK_OVERLAP is nonnegative and smaller than
  CHUNK_SIZE.
- API_MAX_ATTEMPTS is 1 or 2.
- API_TIMEOUT_SECONDS is greater than zero and
  at most 120.
- Retry delays satisfy:
  0 < initial delay <= maximum delay <= 60.
- API_RETRY_EXP_BASE is between 1 and 5.
- API_RETRY_JITTER is between 0 and 5.

Numeric environment settings must be parseable.

A nonempty API key is not proof that the credential
is valid or authorized.

The current get_settings implementation converts
RETRIEVAL_K to an integer but does not explicitly
validate that it is positive.

Validate retrieval settings before changing them.

## 6. Dependency Maintenance

The direct dependency reference is requirements.txt.

The recorded environment snapshot is
requirements-lock.txt.

The snapshot is not a portable, hash-verified
dependency lock.

| Dependency | Recorded version |
|---|---|
| streamlit | 1.68.0 |
| python-dotenv | 1.2.4 |
| pypdf | 7.3.1 |
| langchain-core | 1.9.4 |
| langchain-text-splitters | 1.2.0 |
| langchain-google-genai | 4.6.0 |
| langchain-chroma | 1.2.0 |
| chromadb | 1.5.9 |
| langgraph | 1.3.3 |
| rank-bm25 | 0.2.2 |
| numpy | 2.5.5 |
| httpx | 0.29.0 |
| google-genai | 3.9.0 |

For an approved dependency upgrade:

1. Record the existing package versions.
2. Prepare a separate virtual environment.
3. Install the proposed dependency versions there.
4. Run dependency compatibility checks.
5. Verify imports and application startup.
6. Test indexing, retrieval and graph execution.
7. Test API reliability and error handling.
8. Verify database compatibility using an isolated copy.
9. Update dependency records only after acceptance.

Chroma integration uses internal attributes including
_collection and _client.

The embedding adapter also overrides _build_config.
These integration points require compatibility checks
when dependencies change.

## 7. Document Upload and Indexing

The application exposes document upload and indexing
through the Streamlit interface.

The normal operational sequence is:

1. Review the PDF and its data classification.
2. Confirm that it contains extractable text.
3. Preserve the existing source file when replacing it.
4. Confirm sufficient API quota.
5. Upload the approved document.
6. Save uploaded PDFs.
7. Use Index / Refresh PDFs when indexing is intended.
8. Review the indexing outcome.
9. Verify retrieval using approved reference questions.

Image-only PDFs require external OCR.

Direct PDF upload can overwrite an existing source
file before indexing succeeds.

The upload operation and vector database replacement
are not a single atomic transaction.

Retain a separate copy of the previous PDF before
replacing an existing document.

Do not repeatedly index unchanged documents without
an operational reason.

## 8. Safe Document Replacement

The document replacement implementation is located
in rag_app/document_indexer.py.

Replacement operates on the resolved source path.

The implementation:

1. Validates replacement chunks and source metadata.
2. Captures the existing source records.
3. Generates replacement embeddings.
4. Validates embedding count, shape, finiteness
   and dimension consistency.
5. Creates new record identifiers.
6. Stages the replacement records.
7. Verifies staged records and existing records.
8. Removes the old source records.
9. Verifies the final source records.

If a replacement operation fails after staging begins,
the recovery path attempts to restore the original
records and remove staged records.

ReplacementRecoveryError indicates that recovery
could not be verified.

This is not an atomic database transaction.

Durable crash recovery is not implemented.

Do not assume recovery is possible after abrupt
process termination or external database modification.

Changing a source file path may create a different
source identity rather than replace the old identity.

## 9. Index Synchronization and Health

rag_app/index_state.py maintains process-local
revision and health information.

The state is shared using the resolved database path
and collection name.

The initial state is revision 0 and healthy True.

INDEX_LOCK is a threading.RLock.

A verified document replacement increments the
index revision.

The agentic pipeline then refreshes the BM25 index.

If the BM25 refresh fails after document replacement,
HybridRefreshError is raised.

The committed document should not be reindexed
solely because of this warning.

The hybrid retriever attempts to refresh an outdated
keyword index before retrieval.

If replacement recovery cannot be verified, the
pipeline marks the index unhealthy.

IndexUnhealthyError blocks operations that require
a healthy index.

The UI can disable indexing and chat controls when
the index is unhealthy.

Index health and synchronization are process-local.

Restarting the application resets this in-memory
state. It does not repair the database.

Do not restart solely to bypass an unhealthy-index
restriction.

External database writers and separate processes
are outside this synchronization boundary.

## 10. Gemini API Reliability

The shared HTTP policy is implemented in
rag_app/api_policy.py.

The configured retryable HTTP status codes are:

- 408
- 500
- 502
- 503
- 504
- 529

HTTP 429 is excluded from the configured automatic
retry status codes.

The regression configuration uses a 30-second
timeout and a maximum of two attempts.

The timeout is converted to milliseconds for
the native SDK HttpOptions.

Retry configuration includes:

- Initial delay: 1.0 seconds.
- Maximum delay: 5.0 seconds.
- Exponential base: 2.0.
- Jitter setting: 0.5.

These are transport settings, not a global API
request budget or complete application deadline.

A single question can involve multiple logical
model invocations.

Graph-level retrieval rewriting and answer correction
are separate from transport-level retries.

The graph limits retrieval rewriting to one retry
and answer correction to one attempt.

## 11. API Error Troubleshooting

The following categories are represented in the
inspected API error classification evidence.

The actions below are proposed operator responses,
not automatic application behavior.

| Category | Suggested operator action |
|---|---|
| AUTHENTICATION_ERROR | Verify credential configuration privately. |
| PERMISSION_DENIED | Verify project and model permissions. |
| DAILY_QUOTA_EXCEEDED | Stop live requests and verify quota availability. |
| QUOTA_EXCEEDED | Inspect provider quota information. |
| RATE_LIMITED | Reduce request frequency and review provider limits. |
| MODEL_NOT_FOUND | Verify model availability and identifier. |
| RESOURCE_NOT_FOUND | Verify the requested resource and configuration. |
| NETWORK_ERROR | Inspect connectivity and approved network settings. |
| SERVICE_UNAVAILABLE | Check provider availability before retrying. |
| CONTEXT_OVERFLOW | Review document context size and query scope. |
| INVALID_REQUEST | Inspect request parameters and input validity. |
| INVALID_RESPONSE | Review sanitized diagnostics and response handling. |
| UNKNOWN_ERROR | Investigate without exposing raw credentials. |

The category list is based on inspected source
evidence and is not a claim of exhaustive coverage.

Do not repeatedly submit requests after quota
exhaustion.

Do not rotate credentials to evade provider limits.

Do not publish raw provider exception payloads.

## 12. UI Error and Recovery Decisions

rag_app/ui_errors.py provides sanitized UI error
classification.

UIErrorInfo includes:

- category
- message
- severity
- stop_indexing
- document_committed
- requires_admin

The recovery-specific classifications are:

| Category | Severity | Stop indexing | Document committed | Administrator required |
|---|---|---|---|---|
| REPLACEMENT_RECOVERY_FAILED | error | Yes | No | Yes |
| INDEX_UNHEALTHY | error | Yes | No | Yes |
| HYBRID_REFRESH_FAILED | warning | Yes | Yes | No |

The document_committed field represents the
classifier's recovery decision.

It is not an independent database integrity check.

INVALID_REQUEST and CONTEXT_OVERFLOW are
exceptions to the normal API-error stop-indexing
decision.

Other API classifications normally stop the
current indexing batch.

When a replacement recovery failure occurs:

1. Stop further indexing and retrieval.
2. Preserve the current database state.
3. Preserve the source PDFs.
4. Record sanitized error information.
5. Obtain administrator review.

When HYBRID_REFRESH_FAILED occurs, distinguish
a committed document from a failed keyword refresh.

Do not reindex solely because of this warning.

## 13. Backup Strategy

Backup storage is located under data/backups.

The recorded maintenance baseline contains
57 backup files totaling 24,837,416 bytes.

| Backup directory | Files | Bytes |
|---|---:|---:|
| chroma_pre_context_20261213_124449 | 5 | 7518372 |
| chroma_pre_currency_20261213_161217 | 5 | 8513700 |
| chroma_pre_safe_indexing_20261213_195230_522327 | 5 | 8513700 |
| development_archive_20261213_222214_106262 | 38 | 249495 |
| readme_pre_documentation_20261214_074834_069553 | 2 | 24431 |
| streamlit_pre_ui_errors_20261213_202733_755325 | 2 | 17718 |

These are historical backup records, not a
permanent expected file count.

The retained manifests include:

- development archive manifest.
- README integration manifest.
- Streamlit UI integration manifest.

Backup availability does not establish that every
backup is recoverable.

Local backup storage is not an off-site backup
or disaster recovery service.

Maintain approved external recovery copies when
required by the applicable data policy.

## 14. Backup Creation Procedure

Before an approved database or source change:

1. Stop the application and other database writers.
2. Identify the complete affected storage directories.
3. Create a new timestamped backup destination.
4. Copy the required source files and database files.
5. Record relative paths, file sizes and SHA-256 hashes.
6. Verify the copied inventory against the original.
7. Record the application and dependency versions.
8. Retain the backup outside the active database path.

For Chroma, preserve the complete database directory,
not only chroma.sqlite3.

A file copy taken while database writers are active
may not represent a consistent recovery snapshot.

Do not copy private documents or credentials into
unapproved storage.

No automated backup schedule is established by
this documentation.

## 15. Recovery and Restoration Procedure

Restoration requires explicit approval.

Do not restore directly over the only remaining
copy of the active database.

Use the following controlled sequence:

1. Stop the application and other database writers.
2. Preserve the current failed state separately.
3. Identify the appropriate historical backup.
4. Verify available backup manifests and fingerprints.
5. Copy the selected backup into an isolated location.
6. Verify dependency and database compatibility.
7. Inspect SQLite and Chroma integrity.
8. Verify document counts, metadata and embeddings.
9. Test retrieval using the isolated database.
10. Obtain approval before production restoration.
11. Restore the approved database and matching sources.
12. Verify application startup and retrieval.
13. Retain the previous failed state until closure.

Historical backup versions may not match the current
source code or metadata format.

Do not mix database files from different backups.

Do not assume that a successful file copy proves
semantic or functional recovery.

## 16. Database Integrity Maintenance

The recorded local regression collection contained:

- Four PDF documents.
- 51 indexed chunks.
- 51 unique record identifiers.
- 3072-dimensional stored embeddings.

These counts describe the historical test dataset.
They are not permanent production requirements.

Database integrity checks should examine:

- Complete database file inventory.
- SQLite quick_check and integrity_check.
- Collection availability.
- Record identifiers and document content.
- Metadata completeness.
- Embedding dimensions and finite values.
- Stored-vector retrieval behavior.

A historical Chroma foreign-key discrepancy remains
documented.

The inspected segments table references a singular
collection table, while the available table is named
collections.

Two foreign-key violations were recorded.

The same discrepancy was present in three historical
database backups.

SQLite quick_check and integrity_check succeeded
during the recorded inspection.

No manual schema repair was performed.

Do not modify Chroma internal database tables
without a separately validated migration or
recovery procedure.

Two database file fingerprints changed during
earlier browser validation. The exact cause
remains unverified.

## 17. Embedding and Retrieval Maintenance

The current embedding model reference is
gemini-embedding-001.

The recorded stored embedding dimension is 3072.

Changing the embedding model may make existing
vectors incompatible, even when dimensions match.

For an approved embedding model change:

1. Preserve the existing collection.
2. Prepare an isolated database.
3. Rebuild the approved test dataset.
4. Verify embedding dimensions and content.
5. Test dense retrieval.
6. Test BM25 sparse retrieval.
7. Test reciprocal rank fusion.
8. Compare evidence quality against reference cases.
9. Approve migration only after regression acceptance.

Do not mix embeddings from incompatible models.

The hybrid retriever uses BM25 and Chroma dense
retrieval with reciprocal rank fusion.

The recorded RRF constant is 60.

Changing chunk size, overlap, retrieval depth or
embedding models requires retrieval regression tests.

## 18. Application Startup and Troubleshooting

For an approved local startup:

```powershell
.\venv\Scripts\Activate.ps1
python -m streamlit run app.py --server.port 8501 --server.address 127.0.0.1
```

Use the local browser address displayed by Streamlit.

Stop the foreground application with Ctrl+C.

A local startup check should verify:

- Application title and interface.
- Document upload and indexing controls.
- Existing document availability.
- Chat input availability.
- Sanitized error handling.
- Pending clarification behavior.

For startup failures, inspect:

- Active virtual environment.
- Dependency compatibility.
- Required configuration.
- Port availability.
- Database path and permissions.
- Index health and recovery history.

Do not delete the database as a default
troubleshooting action.

Startup and indexing may initialize or modify
local storage. Use an isolated environment when
production data must remain untouched.

## 19. Security and Data Privacy

Keep actual credentials outside tracked source files.

The current ignore rules exclude:

- .env and .env.* except .env.example.
- .streamlit/ configuration.
- Virtual environments.
- Python caches.
- Development backup files.
- Private PDFs under data/pdfs.
- data/chroma/.
- data/backups/.

The .gitkeep exception allows the PDF directory
placeholder to remain eligible for tracking.

Git ignore rules do not remove previously tracked
files or sensitive content from repository history.

Before an approved Git operation, inspect the exact
files proposed for staging.

Do not stage the entire parent repository.

Document text is sent to Gemini for relevant
embedding and answer-generation operations.

Only upload documents approved for that processing.

The application does not establish enterprise
tenant isolation or a complete access-control system.

Use approved credential storage, data retention
and access policies.

## 20. Existing Deployment Maintenance

The project owner reports an existing GitHub
repository and Streamlit deployment.

The local project currently resides inside a
parent Git repository.

The relationship between the parent repository,
remote repository and deployed revision requires
separate verification.

Do not create a duplicate repository or application
as a default maintenance action.

Before updating the existing deployment:

1. Identify the actual deployed repository.
2. Verify the configured branch and entry point.
3. Verify the intended source revision.
4. Inspect sensitive file exclusion and tracking.
5. Verify the cloud Python and dependency settings.
6. Verify secret configuration without displaying values.
7. Determine how approved documents are supplied.
8. Determine the persistence behavior of cloud storage.
9. Confirm the deployment update and rollback procedure.
10. Obtain approval before pushing or deploying changes.

Local PDF files and vector database files are
excluded by the current Git ignore rules.

Do not assume the cloud application contains the
local indexed documents or database.

Fresh-install and Linux compatibility remain unverified.

The enhanced cloud deployment revision remains
unverified.

## 21. Maintenance Schedule

The following schedule is proposed and has not
been established as an automated maintenance routine.

| Frequency | Proposed activity |
|---|---|
| Before each change | Inventory, backup and change-scope review |
| After each change | Targeted regression and integrity verification |
| Weekly | Review sanitized errors and API usage |
| Monthly | Review dependencies, backup availability and security |
| Before deployment | Verify repository, configuration and regression evidence |
| After deployment | Verify cloud startup and selected smoke scenarios |
| After an incident | Preserve evidence and document corrective actions |

Schedule live tests according to available API quota.

Do not run unnecessary live regression scenarios
solely to increase assertion counts.

## 22. Incident Response and Escalation

When an operational incident occurs:

1. Record the observed symptoms and time.
2. Identify the affected application operation.
3. Capture sanitized error information.
4. Stop unsafe or repeated operations.
5. Preserve relevant files and database evidence.
6. Classify the incident.
7. Select an approved recovery procedure.
8. Verify the recovered state.
9. Record remaining limitations.
10. Obtain closure approval.

Escalate when:

- Replacement recovery cannot be verified.
- The document index is unhealthy.
- Database corruption is suspected.
- Credentials may have been exposed.
- Unauthorized repository changes are detected.
- Private documents may have been disclosed.
- Deployment behavior differs from the approved state.

Do not treat an application restart as evidence
that an incident has been resolved.

## 23. Known Technical and Operational Limitations

The current maintenance boundaries include:

- TD-01: Historical Chroma foreign-key discrepancy.
- TD-02: Unverified cause of earlier database
  fingerprint changes.
- TD-03: Process-local index health.
- TD-04: No durable crash recovery.
- TD-05: Direct PDF upload overwrite behavior.
- TD-06: Ambiguity detection bypass with empty history.
- TD-07: Unexpected ambiguity responses may be
  interpreted as clear.
- TD-08: Mixed-intent and entity-validation edge cases.
- TD-09: Retrieved source pages may exceed answer
  citations.
- TD-10: Generic clarification questions.

Additional operational limitations include:

- No complete retained executable regression suite.
- No single retained regression command.
- No portable, hash-verified dependency lock.
- No verified automated backup schedule.
- No verified cloud persistence or recovery procedure.
- No verified enhanced cloud deployment revision.

These limitations should remain visible until
separately addressed and validated.

## 24. Maintenance Acceptance Checklist

The following checks are proposed for future
approved maintenance changes.

### Before maintenance

- [ ] Confirm the approved change scope.
- [ ] Record the current source revision.
- [ ] Record the protected file inventory.
- [ ] Verify recovery backup availability.
- [ ] Confirm data and credential protection.
- [ ] Confirm API quota if live testing is required.

### After maintenance

- [ ] Verify only approved files changed.
- [ ] Verify source syntax and dependency compatibility.
- [ ] Execute relevant isolated functional tests.
- [ ] Verify database integrity when affected.
- [ ] Verify error handling and recovery behavior.
- [ ] Record regression results and remaining limitations.
- [ ] Verify deployment behavior if deployment changed.
- [ ] Obtain maintenance closure approval.

These checklist items are not marked complete
because they describe future maintenance activities.

## 25. Related Documentation

- [README](../README.md)
- [Technical Architecture](architecture.md)
- [Testing and Validation](testing.md)

Maintain consistency between these documents
when application behavior changes.

This guide is based on inspected implementation
and previously recorded local validation evidence.

It is not a certification of production readiness,
universal recoverability or cloud availability.
