# Contributing

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev,mcp]"
python -m pytest -q
```

Tests use fake embedding providers and do not download a model.

- Keep the CLI and MCP handlers thin; put logic in the domain packages.
- Add a test for each fix or new behaviour.
- Do not add a number to the docs unless a script in `benchmarks/` produced
  it.
- Use conventional commit messages (`feat:`, `fix:`, `docs:`).

Project conventions for coding agents are in [AGENTS.md](AGENTS.md).
