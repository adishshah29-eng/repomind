"""3D PCA picture of the stored embeddings. Visualisation only."""

import json
from contextlib import closing
from pathlib import Path

import numpy as np

from repomind.retrieval.freshness import CandidateFilter
from repomind.storage import (
    connect_database,
    get_index_status,
    iter_vector_batches,
    read_chunk,
    validate_schema,
)

MAX_POINTS = 2000


def project_3d(vectors: np.ndarray) -> tuple[np.ndarray, float]:
    """Return points scaled to [-1, 1] and the variance they keep."""

    points = np.zeros((len(vectors), 3))

    if len(vectors) < 2:
        return points, 0.0

    centered = vectors - vectors.mean(axis=0)
    _, values, axes = np.linalg.svd(centered, full_matrices=False)

    size = min(3, len(values))
    points[:, :size] = centered @ axes[:size].T

    total = float((values ** 2).sum())
    kept = float((values[:size] ** 2).sum()) / total if total else 0.0

    scale = np.abs(points).max()

    if scale > 0:
        points /= scale

    return points, kept


def collect_points(root: Path) -> dict:
    """Project fresh indexed chunks. No source text is included."""

    root = root.resolve()

    with closing(connect_database(root, read_only=True)) as connection:

        validate_schema(connection)
        status = get_index_status(connection)
        fresh = CandidateFilter(root)

        # shortcut: holds every fresh vector before sampling; stream a
        # sample instead if an index reaches hundreds of thousands.
        records = [
            record
            for batch in iter_vector_batches(connection, status.dimensions)
            for record in batch
            if fresh.allows(record.file_path, record.content_hash)
        ]

        total = len(records)

        if total > MAX_POINTS:
            picked = np.linspace(0, total - 1, MAX_POINTS).astype(int)
            records = [records[i] for i in picked]

        vectors = np.array([r.vector for r in records], dtype=np.float64)
        positions, kept = project_3d(vectors)

        points = []

        for record, position in zip(records, positions):

            chunk = read_chunk(connection, record.chunk_id)

            points.append({
                "p": [round(float(v), 4) for v in position],
                "file": chunk.file_path,
                "symbol": chunk.symbol or chunk.kind,
                "lines": f"{chunk.start_line}-{chunk.end_line}",
            })

    return {
        "repository": root.name,
        "total": total,
        "variance": round(kept * 100, 1),
        "stale": len(fresh.stale_files),
        "points": points,
    }


def render_page(data: dict) -> str:
    """Build a self-contained, offline HTML page."""

    template = (Path(__file__).parent / "projection.html").read_text(
        encoding="utf-8"
    )

    # "<" is escaped so file names can never close the script element.
    payload = json.dumps(data).replace("<", "\\u003c")

    return template.replace("__DATA__", payload)
