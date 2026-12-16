# RepoMind

Local, private search over your own code, for you and your coding agent.

RepoMind indexes a repository on your machine and finds the relevant
functions, with file paths and line numbers. Indexing, embeddings and search
run locally on your CPU; no embedding API key is needed. Use it from the
command line, or connect it to an agent such as Claude Code as an
[MCP](https://modelcontextprotocol.io) server.

RepoMind is a learning project: I built it step by step to understand
retrieval-augmented generation (RAG) for code.

> Status: early release (0.1.0). Developed and measured on Windows.

![3D view of this repository's embeddings](docs/images/embeddings-3d.png)

## How it works

![High-level architecture](docs/images/architecture-high-level.png)

Files are scanned (respecting ignore rules), split into line-ranged chunks,
embedded locally and stored in SQLite inside the project's `.repomind/`
folder. A search combines vector, keyword and symbol matches and checks that
each result's file has not changed since it was indexed. Details are in
[docs/architecture.md](docs/architecture.md).

## Features

- **Hybrid search:** embeddings, SQLite FTS5 keyword search and exact symbol
  matching, merged into one ranking.
- **Stale results are dropped:** a file changed since indexing is skipped.
- **Incremental indexing:** unchanged chunks keep their embeddings.
- **Structure-aware chunks** for Python, JavaScript and TypeScript; plain
  text chunks for other formats.
- **Python dependency graph:** what a file imports and what may be affected
  by changing it.
- **Project memory:** notes and decisions saved per repository.
- **CLI and MCP server:** the same index from the terminal or from an agent.
- **3D view:** `repomind visualize` draws the embeddings in your browser.

## Results

These tables are generated from `benchmarks/results/`. Method and limits are
in [docs/benchmarks.md](docs/benchmarks.md). The questions were written and
labelled by an AI assistant (the one that helped build RepoMind) and have not
been independently reviewed. The retrieval questions are on RepoMind's own
code; the Claude Code comparisons were run on scrapy and on a private
repository.

<!-- results:start -->
Measured on commit `23ec5cf` of this repository (74 files, 481 chunks), on Windows-10-10.0.26300-SP0, Intel64 Family 6 Model 142 Stepping 10, GenuineIntel (8 logical CPUs, 7.8 GiB RAM), CPU only, model `BAAI/bge-small-en-v1.5`.

### Finding the right code (48 questions)

Tests and docs excluded from results (the default for agents):

| Mode | Hit@1 | Hit@3 | Hit@5 | MRR@5 |
|---|---|---|---|---|
| semantic | 66.7% | 87.5% | 89.6% | 0.766 |
| keyword | 58.3% | 75.0% | 87.5% | 0.683 |
| hybrid | 60.4% | 87.5% | 91.7% | 0.725 |

Everything searched, including tests and docs:

| Mode | Hit@1 | Hit@3 | Hit@5 | MRR@5 |
|---|---|---|---|---|
| semantic | 58.3% | 79.2% | 83.3% | 0.690 |
| keyword | 41.7% | 66.7% | 68.8% | 0.528 |
| hybrid | 50.0% | 79.2% | 83.3% | 0.642 |

### How much the agent has to read

Median characters, hybrid search. Tokens were not measured here.

| Comparison | RepoMind response | Whole files |
|---|---|---|
| Top 5 files by keyword match (38 questions where both found the answer) | 6,360 | 24,826 |
| Only the correct file, as if already known (44 questions) | 6,298 | 4,034 |

Against opening the top keyword matches, RepoMind returns 74% fewer characters. Against an agent that already knows the one correct file, it returns **more**: files in this repository are small. RepoMind found the answer for 44 of 48 questions; the keyword file ranking for 39.

### Speed and size

| Measure | Median | Runs |
|---|---|---|
| Full index | 64.56 s | 5 |
| Refresh, nothing changed | 1.98 s | 5 |
| Refresh, one file changed | 2.81 s | 5 |
| CLI search, new process | 2.29 s | 5 |
| MCP search, server running | 108.35 ms | 48 |
| Peak memory, full index | 441.89 MiB | 5 |
| Peak memory, CLI search | 245.45 MiB | 5 |
| Index database size | 2.08 MiB | 1 |

### Claude Code with and without RepoMind

On `scrapy` (commit `d890731`): 10 questions, each asked once per setup, model `claude-sonnet-5-5`.

| Measure | Without | With RepoMind |
|---|---|---|
| Input tokens, total (incl. cached) | 1,076,740 | 1,173,390 |
| Input tokens, median | 107,572.5 | 114,886.0 |
| Output tokens, total | 7,979 | 8,161 |
| Turns, median | 4.0 | 4.0 |
| Cost in USD, total | 0.63 | 0.54 |
| Seconds, median | 9.019 | 8.443 |
| Answers naming the expected file | 10 | 10 |

With RepoMind, total input tokens were 9% **higher**, although 7 of 10 questions used fewer. **This run does not show a token saving.** Cost is affected by which run warmed the prompt cache. Which tools the agent called was not recorded.

On a private repository (name, questions and answers not published): 10 questions, one run per setup, model `claude-sonnet-5-5`.

| Setup | Input tokens, total | Change | Used RepoMind | Named expected file |
|---|---|---|---|---|
| Without RepoMind | 1,746,444 | +0% | 0/10 | 8/10 |
| Connected, but never called | 1,606,092 | -8% | 0/10 | 9/10 |
| Claude told to use it | 1,615,018 | -8% | 10/10 | 10/10 |

**This is an early result, not a proven saving.** The run where RepoMind was never called differed from the baseline by about as much, so a gap of this size can be ordinary run-to-run variation. The raw files are private, so you cannot check this table.
<!-- results:end -->

## Quickstart

Needs Python 3.11 or later and Git. Commands are PowerShell.

```powershell
git clone https://github.com/adishshah29-eng/repomind.git
cd repomind
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install ".[mcp]"
repomind model-setup
```

`model-setup` downloads the embedding model once, into
`~/.cache/repomind/models`. Then index any project:

```powershell
repomind init C:\path\to\your\project
repomind search "where are passwords checked" --path C:\path\to\your\project
```

On macOS or Linux use `source .venv/bin/activate`. These platforms have not
been tested yet.

## Connect Claude Code

Run from the project you indexed, with the full path to `repomind.exe` inside
the virtual environment:

```powershell
claude mcp add repomind -- C:\path\to\repomind\.venv\Scripts\repomind.exe serve --path C:\path\to\your\project
```

Twelve tools are exposed: `search_code`, `find_symbol`, `get_file_context`,
`list_indexed_files`, `get_index_status`, `refresh_index`,
`get_repository_tree`, `get_dependencies`, `analyze_impact`, `save_memory`,
`search_memory`, `delete_memory`. See [docs/mcp.md](docs/mcp.md).

## Make Claude actually use it

Connecting the server does not make the agent call it. RepoMind ships a skill
and a project rule in [skills/repomind/](skills/repomind/). From your project
folder:

```powershell
New-Item -ItemType Directory -Force .claude\skills\repomind
Copy-Item C:\path\to\repomind\skills\repomind\SKILL.md .claude\skills\repomind\
Get-Content C:\path\to\repomind\skills\repomind\CLAUDE-snippet.md | Add-Content CLAUDE.md
```

In small tests the skill alone was not reliably followed; the rule's text
given as extra instructions was. Check in your own session that RepoMind
tools are being called. Details in [docs/mcp.md](docs/mcp.md#make-claude-use-it).

## Privacy

Indexing, embeddings and search happen on your machine. A CLI search sends
nothing to any AI service.

A connected coding agent is different: it can send the code RepoMind returns,
saved memories, and any files it reads on its own to its cloud provider.
RepoMind keeps the index local; it does not keep your code away from the
agent.

The databases in `.repomind/` are not encrypted. `.repomind/` contains its
own `.gitignore` so it is not committed.

Ignore rules (`.gitignore`, `.repomindignore`) and common secret file names
are excluded. This is filename filtering, not secret detection: a key pasted
into a source file will be indexed.

## Limitations

- Dependency analysis covers static Python imports only.
- Vector search is exact and grows linearly with the number of chunks.
- Only UTF-8 files up to 1 MiB are indexed.
- The 3D view is a PCA projection that loses most of the information. Search
  does not use it.
- Antigravity and other MCP clients have not been verified.
- Not tested with the network physically disconnected.

## What I learned

- **Connecting an MCP server does not make the agent use it.** In the private
  repository run, Claude had RepoMind connected and called it in 0 of 10
  questions until it was told to.
- **Small token differences are within run-to-run variation.** The run where
  RepoMind was connected but never called differed from the baseline by about
  as much as the run that used it. One run per setup cannot show a saving.
- **Returning less text is not automatically a win.** RepoMind returns far
  less than opening the top keyword matches, but more than reading the one
  correct file when files are small.

## Documentation

- [Installation](docs/installation.md)
- [Command reference](docs/cli.md)
- [MCP setup and tools](docs/mcp.md)
- [Skill and project rule for Claude Code](skills/repomind/)
- [Architecture](docs/architecture.md)
- [Benchmarks](docs/benchmarks.md)
- [Contributing](CONTRIBUTING.md), [Security](SECURITY.md),
  [Changelog](CHANGELOG.md)

## License

[MIT](LICENSE)
