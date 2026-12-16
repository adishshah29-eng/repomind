# RepoMind — Development Progress

Last updated: 2026-12-16

Current focus:
Batch A (Phase 10 closeout) is done. Next is Batch B,
the dashboard API and launcher.

## 1. Status

| Phase | Component | Status |
|---|---|---|
| 0–2 | Package, CLI, scanner, parsing and chunking | Complete |
| 2.5 | Modular repository refactoring | Complete |
| 3–5 | Embeddings, SQLite storage, semantic search | Complete |
| 6 | Hybrid search, FTS5, symbol ranking, freshness | Complete |
| 7 | Incremental indexing | Complete; optional watcher deferred |
| 8 | MCP integration | Verified over stdio; Antigravity unverified |
| 9 | Python dependency graph, tree, impact | Complete |
| 10 | Persistent project memory | Complete |
| 11 | Dashboard and 3D visualization | Pending |
| 12 | Hardening, benchmarks, packaging, release | Pending |

## 2. Current layout of `src/repomind/`

```text
./: cli.py
chunker/: code_chunker.py
commands/: chunks.py, doctor.py, embeddings.py, index.py, intelligence.py, memory.py, scan.py, search.py, serve.py
core/: models.py
embeddings/: base.py, factory.py, local.py
indexing/: files.py, incremental.py, pipeline.py
intelligence/: dependencies.py, models.py, tree.py
mcp_server/: server.py
memory/: store.py
parser/: tree_sitter_parser.py
retrieval/: engine.py, freshness.py, hybrid.py, keyword.py, models.py, semantic.py
scanner/: file_types.py, ignore_rules.py, repository.py
storage/: database.py, keyword_store.py, metadata_store.py, schema.py, vector_store.py
utils/: console.py, vector_math.py
```

Tests are in `tests/unit/` and `tests/integration/`.

## 3. Architecture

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

## 4. Known limitations

- Dependency analysis covers static Python imports only.
  `from package import name` resolves to the package
  `__init__.py`, not the module that defines the name.
- `index`, `scan` and `status` take the repository as an
  argument; memory, search and graph commands use `--path`.
- Memory is stored unencrypted. User approval before saving
  is an instruction to the agent, not enforced by code.
- Historical entries below contain `[actual result]`
  placeholders that were never filled in.

## 5. Next task — Batch B (Phase 11.1)

Dashboard API and launcher: optional `dashboard` extra,
loopback-only `repomind dashboard`, API tests with a
temporary repository and fake provider.

## 6. Session log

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

## 7. Future session log format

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

### 2026-12-16 — Batch A: Phase 10 closeout

Fixed:
- `server.py` had an `IndentationError`; no MCP tool loaded.
- MCP `search_code` returned nothing (displaced `return`).
- A memory database without a table raised a SQL error.
- `.repomind/` was not ignored by Git in other repositories;
  it now gets its own `.gitignore`.
- Piped CLI output crashed on Windows (`UnicodeEncodeError`).

Actual validation:
- Full suite: 190 passed (was 171 passed, 10 failed).
- Disposable repository, real model: memory CLI, rebuild
  survival, memory across two MCP sessions, MCP refresh of
  a new file and retrieval of its symbol, 12 MCP tools.
- SQLite integrity, foreign key and FTS checks: passed.
- Junctioned `.repomind/`: rejected.
- `tree`, `deps` and reverse impact: run on this repository.
- Incremental refresh of this repository: 127 embeddings
  generated, 353 reused.

Not verified:
- Antigravity connection.
- Claude Code reconnection to the fixed MCP server.
- Network-disconnected run (MCP uses offline model loading).

### 2026-12-16 — 3D embedding view

- Scope change: the maintainer wants one 3D screen instead of
  the full dashboard. Dashboard Batches B–D are on hold.
- Added `repomind visualize` (NumPy PCA, one offline HTML page
  in `.repomind/`): `intelligence/projection.py`,
  `projection.html`, `commands/visualize.py`,
  `tests/integration/test_visualize.py`; edited `cli.py` and
  `pyproject.toml` (package data).
- Actual validation: 193 tests passed; 503 points rendered for
  this repository in a headless browser screenshot.
- Not verified: mouse and keyboard interaction, installed wheel.
- Next: maintainer review; measuring token savings was proposed.

### 2026-12-16 — Open-source release preparation

Plan: `docs/development/release-plan.md`.

Done:
- Moved development notes to `docs/development/`; removed the
  agent prompt file and `PRODUCT.md`.
- Added leak tests; excluded more secret file names.
- Added retrieval, context and performance benchmarks with raw
  results, and the Claude Code comparison script.
- Added MIT license, package metadata, CI workflow, README, docs.

Actual validation:
- 199 tests passed in the checkout and in a clean copy with a new
  virtual environment; 198 passed with an empty model cache.
- Wheel installed in a fresh environment: index, search, refresh,
  visualize, deps and 12 MCP tools worked.
- Secret check: pattern scan of Git history only, no matches.

Not verified:
- CI (never run), Linux, macOS, Python 3.12.
- `run_agent_ab.py` (dry run only; maintainer runs it).
- The README `claude mcp add` command.
- Offline use with the network disconnected; Antigravity.

Deliberately not done:
- Ranking was not tuned on the benchmark questions.
- No second repository benchmark; no PyPI name check.

Scrapy comparison (10 questions, Claude Sonnet 5.5): with RepoMind, total
input tokens were about 9% higher; both setups named the expected file 10/10.
No token saving shown. Tool calls were not recorded. Scrapy index: 9,920
chunks in 1601 s on this laptop.

Next: maintainer runs the comparison and a full secret scan,
reviews, commits and pushes.

### 2026-12-16 — Release commit

- Added a Claude Code skill and project rule (`skills/repomind/`),
  architecture diagrams, and a rewritten README.
- A connected server alone was not used by Claude Code; asking directly was
  needed. No token saving is proven.
- `claude -p` benchmark runs did not load `CLAUDE.md` on this machine; cause
  unknown. Loading the rule from `CLAUDE.md` is untested.
- 199 tests passed before the commit. CI result is not yet checked here.

Next: check CI, then repeat the agent comparison with several runs per setup.
