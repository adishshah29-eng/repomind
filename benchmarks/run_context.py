"""How much text an agent reads to reach the answer.

Compares the real MCP search_code response with reading whole files.
Run from the repository root:  python benchmarks/run_context.py
"""

import asyncio
import json
import statistics
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from common import (
    environment,
    expected_ranges,
    export_commit,
    is_hit,
    load_queries,
    save,
)

from repomind.embeddings import create_embedding_provider
from repomind.indexing import build_index
from repomind.mcp_server.server import create_server
from repomind.retrieval.freshness import is_source_path
from repomind.retrieval.keyword import build_match_query
from repomind.scanner import scan_repository

TOP_FILES = 5


async def search(server, query: str) -> str:
    """Return the text an MCP client receives, with default settings."""

    result = await server.call_tool("search_code", {"query": query})
    content = result[0] if isinstance(result, tuple) else result
    return "".join(block.text for block in content)


def main() -> None:

    spec = load_queries()

    with tempfile.TemporaryDirectory() as folder:

        root = Path(folder).resolve()
        export_commit(spec["commit"], root)
        build_index(root, create_embedding_provider(offline=True))
        server = create_server(root)

        # The same files search_code searches by default.
        sources = {
            f.path: (root / f.path).read_text("utf-8-sig", errors="replace")
            for f in scan_repository(root)
            if is_source_path(f.path)
        }

        details = []

        for query in spec["queries"]:

            expected = expected_ranges(root, query)
            response = asyncio.run(search(server, query["query"]))
            results = json.loads(response)["results"]

            found = any(
                is_hit(
                    r["file_path"], r["start_line"], r["end_line"], expected
                )
                for r in results
            )

            terms = build_match_query(query["query"]).replace('"', "")
            terms = terms.split(" OR ")

            ranked = sorted(
                (
                    (-sum(t in text.lower() for t in terms), name)
                    for name, text in sources.items()
                ),
            )
            opened = [name for score, name in ranked[:TOP_FILES] if score]
            answer_files = {name for name, _, _ in expected}

            details.append({
                "id": query["id"],
                "repomind_found": found,
                "repomind_chars": len(response),
                "right_file_chars": min(
                    len(sources[name]) for name in answer_files
                ),
                "keyword_files_found": bool(answer_files & set(opened)),
                "keyword_files_chars": sum(len(sources[n]) for n in opened),
            })

    def median(key: str, rows: list) -> int:
        return round(statistics.median(row[key] for row in rows))

    found = [d for d in details if d["repomind_found"]]
    both = [d for d in found if d["keyword_files_found"]]

    summary = {
        "queries": len(details),
        "repomind_found": len(found),
        "keyword_files_found": sum(d["keyword_files_found"] for d in details),
        "median_chars_when_repomind_found": {
            "repomind_response": median("repomind_chars", found),
            "only_the_right_file": median("right_file_chars", found),
        },
        "when_both_found": {
            "queries": len(both),
            "repomind_response": median("repomind_chars", both),
            "top_keyword_files": median("keyword_files_chars", both),
        },
    }

    save("context.json", {
        "measured_at": datetime.now(timezone.utc).isoformat(),
        "environment": environment(),
        "commit": spec["commit"],
        "unit": "characters (measured). Tokens are not measured here.",
        "top_keyword_files": TOP_FILES,
        "summary": summary,
        "details": details,
    })

    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
