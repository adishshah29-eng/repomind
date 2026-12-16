## Locating code: RepoMind first

You must locate code with the RepoMind MCP tools before any Grep, Glob or Read.

1. At the start of a task, load them in one call:
   `ToolSearch` with query `select:mcp__repomind__search_code,mcp__repomind__find_symbol,mcp__repomind__get_file_context`
2. Search:
   - Plain-language question: `mcp__repomind__search_code(query, top_k)`
   - Known function or class name: `mcp__repomind__find_symbol(symbol)`
3. Read the matching lines with `mcp__repomind__get_file_context(file_path, start_line, end_line)`, or with Read before editing.
4. If results look stale, call `mcp__repomind__refresh_index` and search again.

Use Grep only as a fallback, after RepoMind:
- to find an exact string or literal,
- to find every occurrence of a name (callers, senders, usages),
- when the search results miss what you need. Search results are leads, not complete coverage.

The `repomind` skill describes the same workflow.
