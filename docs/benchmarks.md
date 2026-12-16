# Benchmarks

The numbers are in the [README](../README.md#results). The raw data is in
`benchmarks/results/`.

## Reproduce

From the repository root, after `pip install -e ".[dev,mcp]"` and
`repomind model-setup`:

```powershell
python benchmarks/run_retrieval.py
python benchmarks/run_context.py
python benchmarks/run_performance.py
python benchmarks/report.py --write
```

Each script exports the pinned commit into a temporary folder and indexes
that, so uncommitted files and the benchmark's own questions are not searched.
Timings differ between machines.

## Retrieval

`benchmarks/queries.json` has questions of four types (natural language,
exact symbol, bug description, "where is"), each with the expected function or
class. A result counts as a hit when it is in that file and its line range
overlaps the expected one. Hit@k is the share of questions with a hit in the
first k results. MRR@5 counts a miss as zero.

## Context size

- **RepoMind response:** the exact text an MCP client receives from
  `search_code` with default settings, including metadata.
- **Keyword files:** non-test source files ranked by how many of the
  question's words they contain; the top 5 read in full. This is a simple
  stand-in for searching and opening files, not a recording of a real agent.
- **Correct file only:** the expected file read in full, which assumes the
  agent already knows where to look.

Characters are measured. Token counts are not.

## Claude Code comparison

`benchmarks/run_agent_ab.py` asks 10 questions twice, once with only
Read, Grep and Glob, once with RepoMind's read tools added. It uses your
Claude account and sends the code to Anthropic.

```powershell
python benchmarks/run_agent_ab.py --dry-run
python benchmarks/run_agent_ab.py
python benchmarks/report.py --write
```

The scrapy run used `benchmarks/tasks_scrapy.json`, a clone of scrapy at the
commit named there, and `--name scrapy --repo PATH --tasks FILE`. Its raw
answers are in `benchmarks/results/agent_ab_scrapy/`.

`named_expected_file` only checks that the answer mentions the right file
name. Read the raw answers in `benchmarks/results/agent_ab/` before drawing
conclusions.

## Limits

- Retrieval, context and speed: one small repository, mostly Python.
- The scrapy questions use words that also appear in file names, which may
  favour plain text search.
- Questions written by the AI assistant that helped build the project, not
  independently reviewed.
- One machine.
- 10 agent tasks, one run each, would be too few for firm conclusions.
