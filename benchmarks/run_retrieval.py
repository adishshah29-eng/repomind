"""Retrieval quality on a pinned commit.

Run from the repository root:  python benchmarks/run_retrieval.py
"""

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
from repomind.retrieval import search_repository


def main() -> None:

    spec = load_queries()
    provider = create_embedding_provider(offline=True)

    with tempfile.TemporaryDirectory() as folder:

        root = Path(folder).resolve()
        export_commit(spec["commit"], root)
        status = build_index(root, provider)

        queries = [(q, expected_ranges(root, q)) for q in spec["queries"]]

        # Warm the model so the first query is not timed cold.
        search_repository(root, "warm up", provider)

        runs = []

        for source_only in (False, True):
            for mode in ("semantic", "keyword", "hybrid"):

                details = []

                for query, expected in queries:

                    response = search_repository(
                        root,
                        query["query"],
                        provider,
                        top_k=5,
                        mode=mode,
                        source_only=source_only,
                    )

                    rank = next(
                        (
                            number
                            for number, r in enumerate(response.results, 1)
                            if is_hit(
                                r.file_path,
                                r.start_line,
                                r.end_line,
                                expected,
                            )
                        ),
                        None,
                    )

                    details.append({
                        "id": query["id"],
                        "type": query["type"],
                        "rank": rank,
                        "ms": round(response.duration_ms, 1),
                    })

                runs.append(summarise(mode, source_only, details))

    save("retrieval.json", {
        "measured_at": datetime.now(timezone.utc).isoformat(),
        "environment": environment(),
        "commit": spec["commit"],
        "files": status.files,
        "chunks": status.chunks,
        "queries": len(queries),
        "labelled_by": spec["labelled_by"],
        "runs": runs,
    })

    for run in runs:
        print({k: v for k, v in run.items() if k != "details"})


def summarise(mode: str, source_only: bool, details: list) -> dict:

    count = len(details)
    times = sorted(item["ms"] for item in details)

    def hit_at(k: int) -> float:
        return round(
            sum(1 for d in details if d["rank"] and d["rank"] <= k) / count, 3
        )

    return {
        "mode": mode,
        "source_only": source_only,
        "hit_at_1": hit_at(1),
        "hit_at_3": hit_at(3),
        "hit_at_5": hit_at(5),
        "mrr_at_5": round(
            sum(1 / d["rank"] for d in details if d["rank"]) / count, 3
        ),
        "median_ms": round(statistics.median(times), 1),
        "p95_ms": times[int(0.95 * (count - 1))],
        "details": details,
    }


if __name__ == "__main__":
    main()
