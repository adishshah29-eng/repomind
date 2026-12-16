# RepoMind — Open-Source Release Plan

Written: 2026-12-16
Goal: publish RepoMind v0.1.0 as a public open-source project with
a README where every claim is backed by a reproducible measurement.

## Rules for whoever executes this plan

- Read `AGENTS.md`, `CONTEXT.md` and `progress.md` first.
- Work one batch at a time. Run the full test suite after each batch.
- **Do not commit, push, tag or publish.** Give the maintainer the
  exact PowerShell commands instead.
- Every number in the README must come from a file under
  `benchmarks/results/` that a script in `benchmarks/` produced.
  If a number has not been measured, the README does not state it.
- Record changed files, actual test results and the next step in
  `progress.md` after each batch.
- Do not add heavyweight dependencies without asking.

## Starting point (verified 2026-12-16)

- 193 tests pass. Last commit: `23ec5cf`.
- Uncommitted: the `repomind visualize` 3D view and `PRODUCT.md`.
- Remote: `github.com/adishshah29-eng/repomind`.
- Missing: `LICENSE`, CI, `benchmarks/` content, `docs/` content,
  `CHANGELOG.md`, `CONTRIBUTING.md`, `SECURITY.md`.
- `README.md` still lists every feature as "planned".
- `pyproject.toml` has no license, authors, URLs or classifiers.
- No secrets found in a quick scan of Git history (needs a proper
  scan in Batch 1).

## Decisions the maintainer must make first

| Decision | Options | Recommendation |
|---|---|---|
| License | MIT, Apache-2.0 | MIT (proposed in `CONTEXT.md`) |
| Copyright holder | Your name or handle | Your choice |
| Package name | `repomind` if free on PyPI, else another | Check PyPI first |
| Publish to PyPI? | Yes now, later, or GitHub only | GitHub first, PyPI later |
| Keep agent files public? | `AGENTS.md`, `CONTEXT.md`, `progress.md`, `prompt_to_start_new_ai_agent.md` | Keep `AGENTS.md` and `CLAUDE.md`; move notes to `docs/development/`; delete the prompt file |
| Real agent A/B test (Batch 3c) | Run it or skip it | Run it; it is the strongest proof |

## Batch 1 — Repository cleanup and safety

1. Scan the full Git history for secrets with a local tool
   (for example `gitleaks`, run by the maintainer). If anything is
   found, stop and tell the maintainer before going public.
2. Confirm `.gitignore` excludes `.repomind/`, `.impeccable/`,
   `.venv/`, model caches and databases.
3. Apply the agent-file decision above.
4. Remove or finish `PRODUCT.md` (it was written for the paused
   dashboard design).
5. Add regression tests that ignored, sensitive (`.env`, keys) and
   stale files never appear in `search`, `find_symbol`,
   `get_file_context`, `deps` or `visualize` output.

Done when: history is clean, tests pass, no private or generated
files are tracked.

## Batch 2 — Retrieval quality benchmark

Proves: "RepoMind finds the right code."

1. Create `benchmarks/queries.json`: 40–60 hand-labelled questions
   about this repository, each with the expected file and line range.
   Mix of types: natural language, exact symbol, bug description,
   "where is X configured", freshness questions. Include the known
   miss: "How does the system prevent outdated code from being
   retrieved?" (expected: `retrieval/freshness.py`).
2. Pin the benchmark to a Git commit so results are reproducible.
3. Write `benchmarks/run_retrieval.py` that runs every query in
   semantic, keyword and hybrid modes and writes
   `benchmarks/results/retrieval.json` and a Markdown table.
4. Report hit@1, hit@3, hit@5 and MRR per mode, plus median and
   p95 search latency, with hardware, model and chunk count.
5. Optionally repeat on one well-known public Python repository
   (for example `psf/requests` at a pinned tag) so results are not
   only measured on RepoMind itself.
6. Fix the worst failures only where the benchmark shows a
   measurable gain with no regression. Keep before/after numbers.

Done when: the script runs in one command and the numbers in the
results file are reproducible on the same machine.

## Batch 3 — Token savings proof

Proves: "Agents read less code to find the answer." This is the
project's main claim and it has never been measured.

### 3a. Context size (fully local, required)

For each benchmark query, compare the tokens an agent would read:

- **Baseline:** the full contents of every file a keyword search
  (`grep` for the query's terms) would lead it to open.
- **RepoMind:** the top-5 results returned by `search_code`.

Count tokens offline. Use an exact tokenizer if one is available
locally without sending code anywhere; otherwise use a clearly
labelled estimate (characters ÷ 4) and say so in the README.
Report median tokens per query, total reduction, and whether the
correct code was still included (a saving that drops the answer
does not count).

### 3b. Speed and resources (local, required)

Measure on the same commit and machine: full index time, unchanged
refresh, one-file refresh, cold CLI search, warm MCP search, peak
RAM, database size. Median and p95 over at least 5 runs.

### 3c. Real agent A/B test (maintainer-run, recommended)

Pick 8–10 realistic tasks on a public repository (for example
"find where retries are configured and explain them"). Run each in
Claude Code twice, once with the RepoMind MCP server and once
without, using `claude -p --output-format json` to record input
tokens, output tokens, tool calls and time. Judge each answer as
correct or not. This uses the maintainer's account and sends the
repository to the agent's provider, so the maintainer runs it and
the script only prepares the tasks and collects the JSON.

Done when: `benchmarks/results/` holds the raw outputs and a
summary, and `docs/benchmarks.md` explains the method, the
hardware and the limits.

## Batch 4 — Hardening and packaging

1. Move `CHUNKING_VERSION` out of `indexing.pipeline` into a
   shared module; keep the old import working.
2. Share one safe file-reading function between MCP and other
   callers.
3. Check index compatibility errors (model, dimensions, schema,
   chunking version) and document the rebuild command.
4. Fill `pyproject.toml`: license, authors, description, URLs,
   keywords, classifiers, Python 3.11+.
5. Build the wheel, install it in a fresh virtual environment
   outside the checkout, and run: `doctor`, `model-setup`, `init`,
   `search`, `index`, `visualize`, `serve` (MCP smoke test).
6. Confirm offline use after the one-time model download.

Done when: the installed wheel passes the smoke test.

## Batch 5 — CI

`.github/workflows/ci.yml`:

- Python 3.11 and 3.12 on Windows and Ubuntu.
- `pip install -e ".[dev,mcp]"` then `pytest`.
- Tests use fake embedding providers, so CI never downloads the
  model. A separate, manual-only workflow may run real-model tests.
- Build the wheel and run `twine check`.

Done when: the workflow passes on a branch push (the maintainer
pushes).

## Batch 6 — Documentation and README

### README.md structure

1. **One-line pitch** and a 3D view screenshot or a short GIF of
   search in a terminal.
2. **Why:** agents waste tokens reading whole files; RepoMind
   returns the right lines, locally.
3. **Proof:** a small table with the Batch 2 and 3 headline numbers
   (hit@5, MRR, token reduction, search latency, refresh time),
   each linking to `docs/benchmarks.md`. Show the hardware.
4. **Quickstart:** install, `repomind model-setup`, `repomind init`,
   `repomind search "..."`.
5. **Connect to Claude Code:** the exact `claude mcp add` command
   and the list of 12 MCP tools.
6. **Features:** hybrid search, freshness checks, incremental
   indexing, dependency graph, project memory, 3D view.
7. **How it works:** a short diagram from scanner to MCP.
8. **Privacy:** indexing and embeddings stay local; no API key.
   State plainly that the coding agent may still send retrieved code
   to its own cloud provider, and that local databases are not
   encrypted.
9. **Limitations:** Python-only dependency graph, exact search
   scales linearly, CPU-only, model download needs network once,
   Antigravity not yet verified.
10. **Roadmap, contributing, license.**

### Other files

- `docs/installation.md`, `docs/mcp.md`, `docs/architecture.md`,
  `docs/benchmarks.md`, `docs/cli.md`.
- `SECURITY.md` (threat model, how to report issues).
- `CONTRIBUTING.md` (setup, tests, commit style).
- `CHANGELOG.md` for v0.1.0, including known limitations.
- `LICENSE`.
- Screenshots in `docs/images/`, taken from real runs, with the
  command that produced each one.

Done when: a newcomer can go from clone to a working search and a
Claude Code connection using only the README.

## Batch 7 — Release

1. Run every command in the README in a clean clone.
2. Re-check that every README number matches `benchmarks/results/`.
3. Maintainer reviews the full diff.
4. Maintainer commits, pushes, makes the GitHub repository public,
   tags `v0.1.0` and creates the GitHub release with the wheel.
5. PyPI publication only if decided, after checking name availability.

## Order and gates

| Batch | Gate before the next |
|---|---|
| 1 Cleanup | Clean history, tests pass |
| 2 Retrieval benchmark | Reproducible results file |
| 3 Token proof | Local results; agent A/B if approved |
| 4 Hardening, packaging | Installed-wheel smoke test |
| 5 CI | Green workflow |
| 6 Docs, README | Clone-to-search works from README alone |
| 7 Release | Maintainer approval |

Batches 2 and 3 come before the README on purpose: the README is
written from the measured results, not before them.

## Out of scope for v0.1.0

Full web dashboard, file watcher, JavaScript/TypeScript dependency
graph, semantic memory search, approximate nearest-neighbour index.
