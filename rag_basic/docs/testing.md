# DocuMind Testing and Validation

This document describes the testing performed during
the development and enhancement of DocuMind.

It distinguishes historical execution evidence from
currently retained and independently reproducible
test artifacts.

Related documentation:

- [README](../README.md)
- [Technical Architecture](architecture.md)

## 1. Purpose and Scope

Testing focuses on the local Agentic RAG application,
including document ingestion, retrieval, evidence
processing, answer generation, conversation handling,
index replacement and operational error handling.

The documented results apply to the tested local
configuration.

They do not establish universal answer accuracy,
exhaustive code coverage, production availability
or cloud deployment certification.

## 2. Testing Strategy

The development process used multiple validation layers.

| Testing layer | Purpose |
|---|---|
| Static inspection | Syntax, imports, configuration and source structure |
| Offline functional testing | Controlled inputs and simulated responses |
| Isolated database testing | Retrieval and replacement without production writes |
| Failure injection | Recovery and error handling |
| Live API testing | Actual Gemini integration |
| Browser testing | Streamlit interaction and session behavior |
| Integrity verification | File fingerprints and protected inventory |

Test assertions are not equivalent to unique test cases.

Multiple assertions can belong to a single scenario.

Repeated integrity checks are not treated as additional
functional application coverage.

## 3. Tested Environment

| Component | Tested configuration |
|---|---|
| Operating system | Windows |
| Python | 3.13.7 |
| Streamlit | 1.68.0 |
| LangGraph | 1.3.3 |
| ChromaDB | 1.5.9 |
| LangChain Core | 1.9.4 |
| LangChain Google GenAI | 4.6.0 |
| LangChain Chroma | 1.2.0 |
| Embedding model | gemini-embedding-001 |
| Chat model | gemini-3.5-flash-lite |
| Chunk size | 1000 |
| Chunk overlap | 200 |
| Retrieval K | 8 |
| Collection | pdf_knowledge_base |

The project contains 13 pinned direct dependencies
and a 127-entry installed environment snapshot.

The environment snapshot is not a portable,
hash-verified dependency lock.

Fresh-install and Linux compatibility remain unverified.

## 4. Test Dataset

The accepted local regression collection contained
four PDF documents and 51 indexed chunks.

| Document | Indexed chunks |
|---|---:|
| AeroBrew technical manual | 4 |
| Northstar quarterly business report | 4 |
| CloudDesk IT incident runbook | 4 |
| HR policy | 39 |
| Total | 51 |

Stored embeddings were verified with 3072 dimensions.

The dimension describes the tested collection and is
not a universal requirement for every embedding model.

Document content may be confidential. Local test PDFs,
vector databases and recovery backups are excluded
by the project's Git ignore rules.

## 5. Source and Configuration Validation

Source validation included:

- Python syntax and compilation checks.
- Module import checks.
- AST-based implementation inspection.
- Environment configuration verification.
- Dependency version and compatibility inspection.
- Source fingerprint comparisons.
- Git ignore verification for sensitive files.

The final local source baseline contained 21 Python files.

All 21 source files passed the accepted source
integrity and syntax validation.

The post-cleanup integrity verification recorded
154 successful assertions out of 154.

These are integrity assertions rather than functional
test coverage measurements.

## 6. Document Ingestion Validation

Document ingestion validation addressed:

- PDF path and file type handling.
- Extractable document text.
- Page metadata preservation.
- Document-level context extraction.
- Chunk generation.
- Currency normalization.
- Source identity preservation.
- Embedding and metadata consistency.

The currency normalization enhancement was tested
against the Northstar business report.

The accepted regression collection retained 51 chunks
after the controlled document updates.

Image-only PDFs require external OCR.

Extracted text and metadata can still contain
document-specific parsing limitations.

## 7. Hybrid Retrieval Validation

Hybrid retrieval combines:

- Dense semantic retrieval through Chroma.
- Sparse keyword retrieval through BM25.
- Reciprocal Rank Fusion of ranked results.

The default RRF constant is 60.

The accepted isolated hybrid retrieval suite recorded
111 successful assertions out of 111.

Validation included:

- Dense retrieval using stored vectors.
- Sparse keyword retrieval.
- Target document retrieval.
- Cross-document retrieval.
- Duplicate result handling.
- RRF score calculation.
- Retrieval result limits.
- Sparse index revision synchronization.
- Unhealthy index protection.

Stored-vector tests do not independently establish
live query embedding quality.

The live regression scenarios provide additional
evidence for the tested query embedding integration.

## 8. Agentic Workflow Validation

The LangGraph workflow contains eleven processing nodes.

Testing addressed:

- Ambiguity detection.
- Question contextualization.
- Query analysis.
- Document retrieval.
- Evidence grading.
- Search query rewriting.
- Answer generation.
- Answer evaluation.
- Answer correction.
- Insufficient evidence handling.
- Answer validation failure handling.

The configured graph execution boundaries are:

| Boundary | Value |
|---|---:|
| Maximum retrieval rewrites | 1 |
| Maximum answer corrections | 1 |
| Maximum recent history messages | 6 |

These boundaries are not a global API request budget.

The graph may perform several model operations
during a single user request.

## 9. Conversation Memory and Ambiguity

Conversation testing covered:

- Direct questions.
- Follow-up questions.
- Context-dependent pronouns.
- Recent subject identification.
- Multiple plausible subjects.
- Clarification requests.
- Clarification resolution.
- Pending clarification recovery after errors.

An accepted browser scenario asked:

What does it exclude?

The question was contextualized to the AeroBrew X2
warranty exclusions.

A separate ambiguity scenario used AeroBrew X2 and
Northstar Office Supplies as plausible subjects.

The question:

What is its policy?

Produced a clarification request.

The clarified AeroBrew X2 warranty question was
subsequently answered using the retrieved evidence.

Conversation memory is bounded and is not
durably persisted.

Certain ambiguity and mixed-intent edge cases
remain documented limitations.

## 10. Entity and Evidence Validation

Entity validation testing addressed:

- Product identity.
- Model-specific document scope.
- Formatting variants in model names.
- Explicit model mismatches.
- Unsupported product questions.
- Cross-document evidence.
- Evidence-grounded answer generation.
- Insufficient evidence responses.

The accepted regression included an unsupported
AeroBrew X5 warranty question.

The system returned an insufficient evidence response
rather than applying the AeroBrew X2 warranty to X5.

The regression also included an unsupported question
about the Northstar CEO.

Entity filtering and answer evaluation use heuristics
and model-based decisions.

They are not guarantees of factual correctness.

Retrieved source pages may exceed the pages
explicitly cited in a generated answer.

## 11. API Reliability Testing

The shared Gemini HTTP policy was tested using
controlled transport behavior.

| Validation suite | Accepted assertions |
|---|---:|
| API transport and retry policy | 142/142 |
| API error classification | 153/153 |

The configured retryable HTTP status codes are:

408, 500, 502, 503, 504, 529.

HTTP 429 is excluded from this retryable status list.

The regression-tested configuration uses:

| Setting | Value |
|---|---:|
| HTTP timeout | 30 seconds |
| Maximum configured attempts | 2 |
| Initial retry delay | 1.0 seconds |
| Maximum retry delay | 5.0 seconds |
| Exponential base | 2.0 |
| Jitter | 0.5 |

Testing included simulated transport failures,
retry behavior and error classification.

Controlled transport testing does not establish
provider availability or future quota limits.

Exact HTTP request counts and remaining Gemini
quota were not established by the live regression.

## 12. Safe Document Replacement

Document replacement validation included:

- Existing record capture.
- Replacement chunk validation.
- Embedding count validation.
- Embedding shape and dimension validation.
- Non-finite embedding rejection.
- Staged record verification.
- Existing record preservation before deletion.
- Final replacement verification.
- Recovery of original records after failure.
- Index health handling.
- Sparse index refresh.

The controlled safe indexing validation sequence
recorded 270 successful assertions out of 270.

This sequence included isolated replacement,
failure recovery, backup verification and a
controlled live document replacement.

The controlled AeroBrew replacement retained
51 total records, including 47 unrelated records.

The replacement operation is not an atomic
database transaction.

Durable crash recovery is not implemented.

Index health and synchronization are process-local.

## 13. Streamlit UI Validation

UI testing used controlled backend responses
and simulated error conditions.

| Validation suite | Accepted assertions |
|---|---:|
| UI smoke testing | 53/53 |
| UI health transition regression | 110/110 |

The health transition regression includes repeated
smoke assertions. These totals must not be added
as entirely independent functional coverage.

Validation included:

- Application initialization.
- Successful chat responses.
- Sanitized API error messages.
- Indexing failure handling.
- Unhealthy index protection.
- Disabled chat and indexing controls.
- Pending clarification preservation.
- Session rerun behavior.
- Indexing outcome summaries.

The controlled UI tests do not establish
multi-user isolation or production load capacity.

## 14. Live Regression Scenarios

Ten live regression scenarios were accepted.

| ID | Scenario | Accepted assertions |
|---|---|---:|
| L01 | AeroBrew X2 warranty | 52/52 |
| L02 | Northstar Q2 revenue | 54/54 |
| L03 | CloudDesk SEV-1 response target | 52/52 |
| L04 | Annual earned leave entitlement | 52/52 |
| L05 | Cross-document maintenance and review deadlines | 56/56 |
| L06 | Unsupported Northstar CEO question | 52/52 |
| L07 | Unsupported AeroBrew X5 warranty | 52/52 |
| L08 | Contextualized warranty exclusions | 61/61 |
| L09 | Ambiguous policy question | 54/54 |
| L10 | Clarified AeroBrew warranty question | 64/64 |
| Total | Ten scenarios | 549/549 |

The accepted total includes 548 live assertions
and one corrected offline assertion.

L05 originally contained a citation assertion
that did not accept a valid plural page reference.

The assertion was corrected and validated offline
against the recorded response.

The accepted L05 result therefore does not represent
a second complete live execution.

### Recorded answer expectations

| Scenario | Accepted evidence |
|---|---|
| L01 | 24-month warranty from purchase date |
| L02 | Q2 2026 revenue of INR 4.80 crore |
| L03 | Initial SEV-1 response target of 15 minutes |
| L04 | 18 earned leaves annually, subject to prorating |
| L05 | Descaling every 90 days and post-incident review within five business days after restoration |
| L06 | Insufficient evidence |
| L07 | Insufficient evidence |
| L08 | Misuse, unauthorised repair and failure to descale |
| L09 | Clarification required |
| L10 | Warranty duration, coverage and exclusions |

The expectations describe the tested documents,
not general industry policies.

### Recorded execution metrics

| Metric | Recorded result |
|---|---:|
| Accepted scenarios | 10 |
| Logical chat model invocations | 39 |
| Logical query embedding invocations | 11 |
| Total logical model invocations | 50 |
| Total recorded scenario duration | 36.209 seconds |
| Mean recorded scenario duration | 3.621 seconds |
| Median recorded scenario duration | 3.766 seconds |

Logical model invocations are not necessarily
equivalent to individual HTTP requests.

These historical durations are not performance
service-level objectives.

## 15. Browser Validation

Eight browser validation milestones were accepted.

| ID | Validation milestone |
|---|---|
| B01 | Application startup and page loading |
| B02 | Knowledge base and interface controls |
| B03 | Direct warranty question |
| B04 | Contextualized warranty follow-up |
| B05 | Ambiguity detection |
| B06 | Clarification resolution |
| B07 | Conversation and execution trace verification |
| B08 | Shutdown and post-browser integrity |

The cumulative development record contains
67 accepted manual browser assertions.

The browser milestones and individual assertions
represent different levels of measurement.

Browser validation was performed locally.

The enhanced cloud deployment remains unverified.

## 16. Database Integrity

The final isolated Chroma collection verification
recorded 52 successful assertions out of 52.

The verification addressed:

- Collection availability.
- 51 unique record identifiers.
- Nonempty document content.
- Metadata structure.
- Four-document record distribution.
- 3072-dimensional stored embeddings.
- Finite and nonzero embedding values.
- Stored-vector retrieval.
- Record count preservation.
- Production file fingerprint preservation.

SQLite quick_check and integrity_check succeeded
in the recorded isolated database inspection.

The foreign-key inspection identified two violations
associated with a historical schema discrepancy.

The segments table references a singular collection
table, while the available collection table is plural.

Both segment records were associated with an
existing collection in the diagnostic comparison.

The same discrepancy was observed in three
historical database backups.

No manual schema repair was performed.

Two database file fingerprints changed during
the earlier browser validation period.

The exact cause of those changes remains unverified.

Successful collection queries do not establish
that every stored embedding is semantically correct.

## 17. Test Execution and Reproducibility

The development record contains historical
PowerShell execution outputs and accepted results.

The documentation inspection did not discover
a standalone test suite in the inspected locations.

The following directories were absent:

- tests/
- test/
- scripts/
- reports/
- test_results/
- validation/

No matching root-level test artifacts were discovered.

The project retains recovery backups and manifests,
but these are not a complete executable test suite.

Historical assertions cannot currently be reproduced
by running a single retained regression command.

### Available local verification commands

Run from the project directory with the
appropriate virtual environment active.

```powershell
python --version
python -m pip check
```

The following syntax check parses the production
source without importing the application.

```powershell
python -B -c "import ast; from pathlib import Path; files=[Path('app.py')]+list(Path('rag_app').rglob('*.py')); [ast.parse(p.read_bytes()) for p in files]; print('Parsed files:',len(files))"
```

For a separately approved browser smoke test:

```powershell
python -m streamlit run app.py --server.port 8501 --server.address 127.0.0.1
```

Starting the application can open the local database.

Submitting questions or indexing documents can
consume Gemini API quota.

These commands are not a replacement for the
historical functional regression harnesses.

A future improvement is to retain reusable tests,
fixtures, failure simulations and structured results
in a dedicated test suite.

## 18. Known Limitations

| ID | Limitation |
|---|---|
| TD-01 | Historical Chroma foreign-key discrepancy |
| TD-02 | Exact cause of earlier database fingerprint changes unverified |
| TD-03 | Process-local index health and synchronization |
| TD-04 | No durable crash recovery |
| TD-05 | Direct PDF upload can overwrite source files |
| TD-06 | Ambiguity detection bypass with empty history |
| TD-07 | Unexpected ambiguity response handling |
| TD-08 | Mixed-intent and entity validation edge cases |
| TD-09 | Retrieved source references may exceed answer citations |
| TD-10 | Generic clarification questions |
| QA-01 | Standalone reusable regression suite not retained in inspected locations |
| QA-02 | Fresh-install and Linux compatibility unverified |
| QA-03 | Enhanced cloud deployment revision unverified |

Additional boundaries include:

- Image-only PDFs require external OCR.
- Conversation history is not durably persisted.
- Document replacement is not atomic.
- Authentication and tenant isolation are not
  established by the local regression.
- Performance under concurrent production load
  has not been established.

## 19. Future Regression Checklist

The following checklist is proposed for future
changes and releases.

### Offline verification

- [ ] Verify production source syntax.
- [ ] Verify configuration and dependency pins.
- [ ] Verify dependency compatibility.
- [ ] Verify sensitive file exclusion rules.
- [ ] Verify recovery backup availability.
- [ ] Record the protected file inventory.

### Isolated functional verification

- [ ] Test document ingestion and metadata.
- [ ] Test dense, sparse and hybrid retrieval.
- [ ] Test graph routing and execution boundaries.
- [ ] Test entity mismatch handling.
- [ ] Test conversation memory and ambiguity.
- [ ] Test insufficient evidence responses.
- [ ] Test document replacement and recovery.
- [ ] Test API failure classification.
- [ ] Test unhealthy index behavior.

### Approved live verification

- [ ] Confirm available API quota.
- [ ] Use an isolated regression database where practical.
- [ ] Execute the ten reference scenarios.
- [ ] Record model invocation counts.
- [ ] Verify answer evidence and citations.
- [ ] Record failures and unexpected behavior.

### Browser and deployment verification

- [ ] Verify application startup.
- [ ] Verify document and chat controls.
- [ ] Verify clarification and error handling.
- [ ] Verify database integrity after testing.
- [ ] Verify the existing deployment repository and revision.
- [ ] Verify cloud secrets without exposing credentials.
- [ ] Verify cloud startup and selected smoke scenarios.

These are proposed future checks, not claims
that a new test execution has already occurred.

## 20. Release Acceptance Criteria

A future release should be evaluated against
the following proposed criteria:

- Required regression scenarios pass.
- Unexpected failures are investigated.
- Known limitations are documented.
- Protected files have no unintended changes.
- Recovery backups are available and verified.
- Credentials and private documents are not published.
- Dependency compatibility is reviewed.
- Database integrity is assessed.
- Deployment repository and revision are confirmed.
- Cloud smoke testing is completed where applicable.

The existing local validation results do not
automatically satisfy cloud release acceptance.

A new deployment or repository is not required
merely because documentation has been updated.

Deployment changes require separate review.

---

This document records historical local testing evidence
and proposed future verification practices.

It is not a certification of production readiness,
a code coverage report or an executable test suite.
