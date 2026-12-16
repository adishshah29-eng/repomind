# MCP setup and tools

`repomind serve --path <project>` is a stdio MCP server bound to one
repository. Index the project first with `repomind init`.

## Claude Code

```powershell
claude mcp add repomind -- C:\path\to\repomind\.venv\Scripts\repomind.exe serve --path C:\path\to\your\project
```

Add one server per project. Use full paths.

## Tools

| Tool | What it does |
|---|---|
| `search_code` | Semantic, keyword or hybrid search. Excludes tests and docs unless `source_only=false` |
| `find_symbol` | Exact function, class or method definitions |
| `get_file_context` | Current lines of an eligible file, at most 200 per call |
| `list_indexed_files` | Paginated file list |
| `get_index_status` | File, chunk and embedding counts |
| `refresh_index` | Incremental re-index |
| `get_repository_tree` | Project structure |
| `get_dependencies` | Python imports, incoming or outgoing |
| `analyze_impact` | Python files that may be affected by a change |
| `save_memory` | Store a note for this repository |
| `search_memory` | Keyword search over notes |
| `delete_memory` | Delete a note by ID |

Results are limited to 20 per search and 4000 characters per result.

The tool descriptions ask the agent to save memories only with your approval.
That is an instruction to the agent, not something RepoMind enforces.

## Make Claude use it

Connecting the server does not make the agent use it. RepoMind ships a skill
and a project rule. From your project folder:

```powershell
New-Item -ItemType Directory -Force .claude\skills\repomind
Copy-Item C:\path\to\repomind\skills\repomind\SKILL.md .claude\skills\repomind\
Get-Content C:\path\to\repomind\skills\repomind\CLAUDE-snippet.md | Add-Content CLAUDE.md
```

What has been tried so far, on three questions each: the skill alone was not
reliably followed. The rule's text, given to Claude as extra system
instructions, led to RepoMind search in all three. Loading the rule from
`CLAUDE.md` itself has not been tested. Check in your session that RepoMind
tools are called.

## Other clients

Antigravity and other MCP clients have not been verified.
