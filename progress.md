# RepoMind — Development Progress

Last initialized: 2026-12-15

Current focus:
Establish shared agent context, verify Phase 2,
then modular refactoring.

## 1. Status

| Phase | Component | Status |
|---|---|---|
| 0 | Python package, CLI, development setup | Complete — maintainer confirmed |
| 1 | Scanner, file filtering, scanner tests | Complete — maintainer confirmed |
| 2 | Tree-sitter parsing and intelligent chunking | Code supplied; local implementation/test status unconfirmed |
| 2.5 | Modular repository refactoring | Planned; not confirmed applied |
| 3 | Local embeddings | Pending |
| 4 | Persistent SQLite vector and metadata storage | Pending |
| 5 | Semantic search | Pending |
| 6 | Hybrid search and ranking | Pending |
| 7 | Incremental indexing and optional watching | Pending |
| 8 | MCP / Claude Code / Antigravity integration | Pending |
| 9 | Dependency and symbol graph | Pending |
| 10 | Persistent project memory | Pending |
| 11 | Interactive 3D dashboard | Pending |
| 12 | Benchmarking, packaging and open-source release | Pending |

Do not infer completion from code snippets supplied in chat.

Verify with source inspection and tests.

The first agent to work here should update this status
from the actual checkout.

## 2. Current folder structure — expected pre-refactor baseline

This is the last described layout if Phase 2 was applied.

Phase 2 paths are marked with `*`.

It is not a live filesystem listing.
Generated folders and files are omitted.

```text
RepoMind/
├── src/repomind/
│   ├── __init__.py
│   ├── cli.py
│   ├── scanner.py
│   ├── models.py *
│   ├── parser.py *
│   └── chunker.py *
├── tests/
│   ├── test_scanner.py
│   └── test_chunker.py *
├── benchmarks/
├── docs/
├── pyproject.toml
├── README.md
├── .gitignore
├── AGENTS.md
├── CONTEXT.md
├── progress.md
└── CLAUDE.md
```

## 3. Target folder structure — after Phase 2.5

```text
RepoMind/
├── src/repomind/
│   ├── __init__.py
│   ├── cli.py
│   ├── core/
│   │   ├── __init__.py
│   │   └── models.py
│   ├── commands/
│   │   ├── __init__.py
│   │   ├── doctor.py
│   │   ├── scan.py
│   │   └── chunks.py
│   ├── scanner/
│   │   ├── __init__.py
│   │   ├── repository.py
│   │   ├── ignore_rules.py
│   │   └── file_types.py
│   ├── parser/
│   │   ├── __init__.py
│   │   └── tree_sitter_parser.py
│   ├── chunker/
│   │   ├── __init__.py
│   │   └── code_chunker.py
│   └── utils/
│       ├── __init__.py
│       └── console.py
├── tests/
│   ├── unit/
│   │   ├── test_scanner.py
│   │   └── test_chunker.py
│   ├── integration/
│   └── fixtures/
├── benchmarks/
├── docs/
├── pyproject.toml
├── README.md
├── .gitignore
├── AGENTS.md
├── CONTEXT.md
├── progress.md
└── CLAUDE.md
```

Future modules — create only when needed:

```text
src/repomind/
├── embeddings/
│   ├── base.py
│   ├── local.py
│   ├── factory.py
│   └── cloud.py (later)
│
├── storage/
│   ├── database.py
│   ├── schema.py
│   ├── vector_store.py
│   ├── keyword_store.py
│   └── metadata_store.py
│
├── indexing/
│   ├── pipeline.py
│   ├── incremental.py
│   └── watcher.py
│
├── retrieval/
│   ├── semantic.py
│   ├── keyword.py
│   ├── hybrid.py
│   └── ranking/context building
│
├── graph/
│   ├── dependencies.py
│   ├── symbols.py
│   └── projection.py
│
├── memory/
│   ├── manager.py
│   └── retrieval.py
│
├── integrations/
│   ├── claude.py
│   └── antigravity.py
│
└── mcp/
    ├── server.py
    └── tools.py
```

Additional future project directories and files:

```text
dashboard/
examples/
scripts/
.github/workflows/
LICENSE
CONTRIBUTING.md
```

The MIT license is proposed, pending confirmation.

## 4. Architecture

```text
+-----------------------------------------+
|           PRESENTATION LAYER            |
|       CLI / MCP / dashboard             |
+--------------------+--------------------+
                     |
+--------------------v--------------------+
|           APPLICATION LAYER             |
|     indexing / retrieval / memory       |
+--------------------+--------------------+
                     |
+--------------------v--------------------+
|            PROCESSING LAYER             |
| scanner / parser / chunker / embeddings |
+--------------------+--------------------+
                     |
+--------------------v--------------------+
|           PERSISTENCE LAYER             |
| SQLite / vectors / FTS5 / metadata      |
+-----------------------------------------+

CORE: Shared models and configuration
```

Application services coordinate processing and persistence.

CLI, MCP and dashboard reuse these services.

Processing and storage must not import the presentation layer.

See `CONTEXT.md` for the data flow and technology stack.

## 5. Validation baseline and limitations

- Maintainer confirmed Phase 0 and 1 commands and tests worked.
- Seven scanner tests were supplied.
- Exact test log was not shared.
- Phase 2 adds 14 chunker/parser tests.
- Expected total is 21, not a confirmed test result.
- Existing CLI commands: `doctor`, `scan`.
- `chunks` is available when Phase 2 is implemented.
- Scanner uses an extension allowlist.
- Scanner excludes common sensitive filenames.
- Scanner supports nested ignore rules.
- Maximum eligible file size is 1 MiB.
- Full Git ignore parity and secret detection are not guaranteed.
- Phase 2 design supports five syntax-aware extensions
  with text fallback.
- Nested symbol coverage, same-line precision,
  and tokenizer-aware chunking are limited.
- No embedding model or persistent index has been implemented
  in the supplied code.

## 6. Next task — Phase 2.5

1. Inspect Git status, current tree and installed
   package configuration.

2. Verify Phase 2 exists and run the full baseline suite.
   Finish or repair Phase 2 first if needed.

3. Move shared models, scanner, parser, chunker and CLI
   commands into the target modules.

4. Preserve package-level imports, for example:

   from repomind.scanner import scan_repository

5. Remove conflicting flat files once moved.

6. Split scanner rules and file types from traversal.

7. Keep CLI registration centralized.

8. Reinstall the editable package.

9. Verify CLI commands and tests.

10. Add regression tests if behavior changes.

11. Replace the expected current tree with the observed layout.

12. Record actual test output.

13. Mark verified phases complete.

14. Suggest a refactor commit.

15. Begin Phase 3 only after refactoring is verified
    and the maintainer requests the next phase.

Suggested refactor commit:

refactor: reorganize RepoMind into modular architecture

## 7. Session log

### 2026-12-15 — Agent handoff documentation

Work:
- Establish AGENTS.md.
- Establish CONTEXT.md.
- Establish progress.md.
- Establish optional Claude compatibility bridge.

Source of status:
Conversation and maintainer confirmation of Phases 0–1.

No live repository inspection.

Tests run:
None for this documentation update.

No test result claimed.

Blocker:
Actual Phase 2 and refactor status must be checked locally.

Next action:
Verify checkout and execute Section 6 when requested.

## 8. Future session log format

For future entries record:

- Date
- Task
- Files changed
- Decisions
- Actual validation
- Blockers
- Next action
- Commit hash, if available

Keep this log concise and retain historical evidence.

### 2026-12-15 — Phase 3: Local Embedding Engine

#### Implementation

- Implemented abstract embedding provider.
- Implemented FastEmbed local provider.
- Implemented provider factory.
- Implemented cosine similarity.
- Added lazy model loading.
- Added global model caching.
- Added batch-based embedding generation.
- Added CPU-only inference.
- Added model-setup CLI command.
- Added embed-demo CLI command.

#### Model configuration

- Model: BAAI/bge-small-en-v1.5
- Runtime: ONNX Runtime
- Dimensions: 384
- Data type: Float32
- Bytes per vector: 1536
- Batch size: 8
- Inference threads: 2
- Provider: Local
- Embedding API cost: Zero

#### Actual validation

| Query | Top result | Score | Duration |
|---|---|---:|---:|
| Where are user passwords validated? | authenticate_user | 0.7251 | 1.448s |
| Where are passwords validated? | authenticate_user | 0.7010 | 1.467s |
| How is the dashboard rendered? | render_dashboard | 0.7936 | 1.699s |
| How does authentication work? | authenticate_user | 0.6979 | 1.514s |

- Correct top-ranked results: 4/4
- Demo Recall@1: 100%
- Average demo duration: 1.532 seconds
- Existing scanner and chunker tests: 21 passed
- Existing test execution time: 0.37 seconds
- Embedding-specific tests: Pending verification
- Real local inference: Verified
- Disconnected-network inference: Not independently confirmed

These results represent a small demonstration,
not a production retrieval benchmark.

#### Known limitations

- Embeddings currently exist only in memory.
- Document embeddings are regenerated for each demo.
- No persistent database.
- No complete repository indexing pipeline.
- No incremental indexing.
- No tokenizer-aware chunk enforcement.
- No hybrid retrieval.
- No production retrieval benchmarks.

#### Next milestone

Phase 4 — Persistent Vector Storage and Repository Indexing.

### 2026-12-16 — Phase 4: Persistent Storage and Indexing

#### Objective

Build a persistent repository indexing system that combines
the scanner, parser, chunker, local embedding provider
and SQLite storage.

#### Files created

- src/repomind/storage/__init__.py
- src/repomind/storage/database.py
- src/repomind/storage/schema.py
- src/repomind/storage/metadata_store.py
- src/repomind/storage/vector_store.py
- src/repomind/indexing/__init__.py
- src/repomind/indexing/pipeline.py
- src/repomind/commands/index.py
- tests/unit/test_storage.py
- tests/integration/test_indexing.py

#### Files modified

- src/repomind/cli.py
- progress.md

#### Architecture decisions

- Use SQLite for persistent repository indexing.
- Maintain a database per indexed repository.
- Store embeddings as little-endian Float32 BLOBs.
- Store source paths, symbols and inclusive line ranges.
- Store SHA-256 file content hashes.
- Use foreign keys and cascading deletions.
- Record the embedding model and vector dimensions.
- Use database schema versioning.
- Process one file at a time.
- Reuse the existing embedding provider interface.
- Use transactions for atomic index replacement.
- Preserve the previous index if a rebuild fails.
- Keep database operations inside the storage module.

#### Database structure

- files
- chunks
- embeddings
- index_metadata

#### CLI commands introduced

- repomind init
- repomind index
- repomind status

#### Generated project data

.repomind/
    index.db

#### Validation

- Storage tests: [actual result]
- Indexing integration tests: [actual result]
- Full test suite: [actual result]
- Indexed files: [actual count]
- Generated chunks: [actual count]
- Stored embeddings: [actual count]
- Database size: [actual size]
- Indexing duration: [actual duration]
- Restart persistence: [actual result]
- Offline indexing: [actual result]

#### Known limitations

- Index command currently performs a full rebuild.
- Semantic repository search is not implemented yet.
- No SQLite FTS5 keyword index yet.
- No automatic file monitoring.
- No tokenizer-aware chunk size enforcement.
- Source freshness must be checked during future retrieval.
- UTF-8-incompatible files are skipped.
- Large repository performance is not yet benchmarked.
- Exact model artifact revision is not yet tracked.

#### Next task

Phase 5 — Semantic Repository Retrieval.

Implement query embedding, stored vector retrieval,
cosine similarity ranking, top-K results and source
freshness verification.

### Phase 4 — Verified Results

- Full test suite: 48 passed
- Test duration: 1.62 seconds
- Indexed files: 44
- Total chunks: 194
- Stored embeddings: 194
- Skipped files: 0
- Database size: 0.59 MiB
- Embedding dimensions: 384
- Vector format: float32-le
- Repository indexing: Verified
- Persistent database status: Verified
- Offline full rebuild: Not explicitly confirmed

### Phase 5 — Semantic Repository Retrieval

#### Objective

Implement natural-language retrieval against persistent
repository embeddings without regenerating document vectors.

#### Files created

- src/repomind/retrieval/__init__.py
- src/repomind/retrieval/models.py
- src/repomind/retrieval/semantic.py
- src/repomind/retrieval/freshness.py
- src/repomind/commands/search.py
- tests/unit/test_retrieval.py
- tests/integration/test_search.py

#### Files modified

- src/repomind/storage/vector_store.py
- src/repomind/storage/__init__.py
- src/repomind/utils/vector_math.py
- src/repomind/cli.py
- progress.md

#### Architecture decisions

- Exact cosine similarity retrieval.
- NumPy batch vectorization.
- Bounded vector batch processing.
- Default vector batch size: 256.
- Top-K ranking using a min-heap.
- Read-only SQLite connections.
- Consistent database read transaction.
- Embedding model compatibility validation.
- Source freshness verification using SHA-256.
- Source eligibility verification.
- Per-search source hash caching.
- Structured search response models.
- Human-readable CLI and JSON output.
- Retrieve full source content only for final results.

#### CLI introduced

repomind search "query"
repomind search "query" --top-k 5
repomind search "query" --show-content
repomind search "query" --json
repomind search "query" --path <repository>

#### Validation

- Retrieval unit tests: [actual result]
- Retrieval integration tests: [actual result]
- Full test suite: [actual result]
- Real repository search: [actual result]
- Search latency: [actual measurement]
- JSON output: [actual result]
- Stale source detection: [actual result]

#### Known limitations

- Exact vector search scales linearly with vector count.
- No approximate nearest-neighbor index.
- No keyword or symbol search yet.
- No hybrid ranking.
- No incremental indexing.
- New and changed files require index refresh.
- Freshness checks cover competitive search candidates.
- Source files may change after verification.
- Exact embedding model artifact revision is not tracked.
- No production retrieval benchmark.

#### Next task

Phase 6 — Hybrid Retrieval.

Introduce SQLite FTS5 keyword retrieval, BM25,
symbol search and Reciprocal Rank Fusion.

#### Phase 7 — Final Validation

- Incremental integration tests: 21 passed
- Complete test suite: 140 passed
- File additions: Verified
- File modifications: Verified
- File deletions: Verified
- File renaming: Verified
- Ignore rule synchronization: Verified
- Embedding reuse: Verified
- Embedding byte preservation: Verified
- FTS5 synchronization: Verified
- Transaction rollback: Verified
- Database integrity: Verified
- Import regression tests: Passed

#### Measured performance

- Historical full rebuild: 51.11 seconds
- Incremental refresh: 13.93 seconds
- Unchanged refresh: 0.86 seconds
- Unchanged embedding reuse: 100%

#### Status

Phase 7 completed.

#### Next milestone

Phase 8 — MCP Server Integration.

### Phase 8 — MCP Integration

- Claude Code MCP connection verified.
- Repository status: 64 files and 395 embeddings.
- Real repository retrieval verified.
- Exact symbol retrieval verified.
- Source inspection verified.
- MCP refresh tool: manual verification pending.
- Antigravity integration: pending verification.

### Phase 9 — Repository Intelligence

- Implemented Python AST dependency extraction.
- Implemented absolute and relative import resolution.
- Implemented repository tree exploration.
- Implemented internal dependency graph.
- Implemented reverse dependency lookup.
- Implemented transitive impact analysis.
- Implemented circular traversal protection.
- Added tree and deps CLI commands.
- Added three MCP intelligence tools.

#### Validation

- Integration tests: [actual result]
- Full test suite: [actual result]
- CLI verification: [actual result]
- Claude Code verification: [actual result]

#### Limitations

- Dependency analysis currently supports Python.
- Static imports only.
- Dynamic imports and runtime dependencies are not resolved.
- Dependency graph generated from current source.
- No persistent graph cache yet.
- Impact analysis identifies possible affected files,
  not guaranteed behavioral changes.

#### Next milestone

Phase 10 — Persistent Project Memory.
### Phase 10 — Persistent Project Memory

#### Implementation

- Repository-scoped persistent memory.
- Independent SQLite memory database.
- Decision, context, handoff and note categories.
- Case-insensitive keyword retrieval.
- Memory category filtering.
- Explicit memory deletion.
- Three memory CLI commands.
- Three additional MCP tools.
- Total MCP tools: 12.

#### Validation

- Integration tests: [actual result]
- Complete test suite: [actual result]
- CLI verification: [actual result]
- MCP verification: [actual result]
- Cross-session persistence: [actual result]

#### Limitations

- Keyword-based memory retrieval.
- No automatic memory extraction.
- No semantic memory ranking.
- Memory is stored locally without encryption.
- Memory requires explicit saving.

#### Next phase

Phase 11 — Interactive Dashboard and 3D Visualization.