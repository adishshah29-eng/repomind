# CONTEXT.md — RepoMind Project Context

## 1. Product vision

RepoMind is a local-first, open-source codebase intelligence
and retrieval engine for AI coding agents.

Index once, retrieve intelligently, update incrementally.

The developer should be able to initialize RepoMind from any
project root, then ask an agent a natural-language question
such as:

"Fix the login button crashing."

The agent should retrieve relevant files, symbols, source
snippets, line ranges, and eventually dependencies.

It should then verify the actual source, edit it, and test
the fix using its own tools.

The long-term product combines:

- Codebase RAG
- Universal folder/document retrieval
- Persistent project memory
- Visual codebase exploration

Claude Code is the primary integration.
Google Antigravity is the second.

Other MCP-compatible agents can follow.

## 2. Requirements and constraints

- Windows-first development.
- Portable Python implementation where practical.
- Development hardware: Intel Core i7-8650U.
- 4 CPU cores / 8 threads.
- 8 GB RAM.
- Integrated graphics.
- Python 3.11.9 via `python`.
- The `py` launcher also sees Python 3.14.8.
- Use the Python 3.11 virtual environment.
- Git, Node.js and npm are available.
- SQLite FTS5 is verified.
- uv was not installed at setup, so use pip and venv.
- No fixed target repository language.
- Start with Python, JS, JSX, TS and TSX structural parsing.
- Use text fallback for other eligible formats.
- Local CPU embedding inference only for now.
- No embedding API keys.
- One-time package/model downloads are acceptable.
- Runtime indexing and retrieval must work offline.
- Frameworks are allowed where useful.
- Prioritize a balance of accuracy, speed, RAM usage,
  privacy, and maintainability.
- Single-user MVP.
- Open-source release later.
- MIT license is proposed, not finalized.
- RepoMind is a working name; publishing availability
  is unverified.

## 3. Technical direction

| Component | Current choice or planned approach |
|---|---|
| Packaging / CLI | setuptools, pip, venv, Typer, Rich |
| Scanning | pathlib, os.scandir, PathSpec |
| Parsing / chunking | Tree-sitter, source-line metadata, text fallback |
| Embeddings (planned) | FastEmbed + ONNX Runtime, BAAI/bge-small-en-v1.5, 384 dimensions |
| Persistence (planned) | Per-project SQLite, float32 vector BLOBs, FTS5 |
| Search (planned) | NumPy cosine similarity, BM25, symbol search, reciprocal rank fusion |
| Updates (planned) | File/content hashes, manual refresh first, optional Watchdog |
| Agent access (planned) | Local stdio MCP server, agent-specific setup helpers |
| Graph / dashboard (planned) | Static dependency analysis, NetworkX, PCA then optional UMAP, Plotly.js; React/FastAPI if justified |
| Testing | Pytest; later retrieval and agent-task benchmarks |

The embedding model is an initial candidate, not a proven
code-retrieval winner.

Benchmark before replacing it or adding a vector database.

Keep provider interfaces model-independent.

Never mix incompatible embedding models in a single search index.

## 4. Architecture and data flow

```text
Local project root
  -> scanner + ignore rules
  -> parser + symbol extraction
  -> structure-aware / fallback chunks
  -> contextual embedding text + local embedding provider
  -> SQLite (files, chunks, vectors, keyword index)
  -> semantic + keyword + symbol retrieval
  -> rank fusion + fresh source verification
  -> CLI / MCP / dashboard
  -> Claude Code or Antigravity
```

Application orchestration belongs in `indexing/` and `retrieval/`.

Shared types belong in `core/`.

Processing modules must not depend on presentation modules.

Agent integrations consume retrieval services rather than
implement search themselves.

The existing chunk contract includes:

- ID
- Relative file path
- Language
- Optional symbol
- Kind
- Inclusive 1-based start/end lines
- Source content
- Contextual embedding text

Chunk IDs are deterministic and currently include location
and content.

Later, separate content hashes can allow reuse when lines move.

Planned local project data:

```text
.repomind/
├── index.db
└── config.toml
```

Cache model weights outside individual project indexes.

Store model identity/version, dimensions and chunking schema
with the index.

Never commit generated indexes.

## 5. Intended developer experience

These commands describe the intended product.
Not all are implemented yet.

```powershell
repomind init
repomind index
repomind search "login button crashing"
repomind status
repomind watch
repomind connect claude
repomind connect antigravity
repomind graph
```

MCP tools should eventually support:

- Semantic code search
- Symbol lookup
- Current file context
- Dependencies
- Project structure
- Index status
- Explicit project memory operations

RepoMind retrieves context.

The coding agent diagnoses, edits and tests.

External agents may still use cloud inference.

The dashboard should distinguish three views:

1. A 3D projection of embedding vectors.
2. A code dependency graph.
3. A repository tree.

PCA/UMAP coordinates are approximate visualizations,
not the vectors used for retrieval.

## 6. Success criteria

- Index a local folder safely.
- Retrieve useful, source-grounded results without
  an embedding API.
- Return current paths, symbols and exact source line ranges.
- Detect stale data.
- Reindex only changed content.
- Remove deleted records.
- Work on an 8 GB Windows machine without required
  background services.
- Measure retrieval recall@k.
- Measure Mean Reciprocal Rank (MRR).
- Measure retrieval latency and indexing time.
- Measure peak RAM and disk usage.
- Measure agent task success and token use against a baseline.

Initial engineering goals:

- Warm search under 500 ms for modest repositories.
- Active retrieval RAM under 500 MB where practical.
- No embedding API cost.
- Offline retrieval.
- No mandatory GPU.

These are targets, not measured results.

For implementation status, the current tree, and the next task,
read `progress.md`.