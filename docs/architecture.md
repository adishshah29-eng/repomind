# Architecture

![High-level architecture](images/architecture-high-level.svg)

![Low-level architecture](images/architecture-low-level.svg)

| Package in `src/repomind/` | Responsibility |
|---|---|
| `scanner` | Eligible files; skips links, ignored and sensitive names |
| `parser`, `chunker` | Symbols and line-ranged chunks |
| `embeddings` | Provider interface and the local FastEmbed provider |
| `storage` | SQLite schema and queries |
| `indexing` | Full build and incremental refresh |
| `retrieval` | Ranking and freshness checks |
| `intelligence` | Python dependency graph, tree, 3D projection |
| `memory` | Per-repository notes in a separate database |
| `commands`, `mcp_server` | Thin presentation layer |

## Chunking

A chunk is at most 60 lines or about 1200 characters (a single longer line
stays whole). Python, JavaScript and TypeScript are split along functions and
classes; other files, or files that fail to parse, are split as text. Each
chunk is embedded together with its path, language and symbol name.

## Storage

`.repomind/index.db` holds file hashes, chunks, 384-dimension float32
vectors and an FTS5 keyword table. `.repomind/memory.db` holds notes and is
not touched by a rebuild.

## Ranking

Hybrid search takes candidates from cosine similarity (weight 1.0), BM25
(1.2) and exact symbol matches (2.0) and merges them with Reciprocal Rank
Fusion (constant 60). These weights were not tuned on the benchmark.

## Freshness

Before returning a result, its file's SHA-256 is compared with the indexed
hash. A file that changed, was deleted or became ignored is skipped.
