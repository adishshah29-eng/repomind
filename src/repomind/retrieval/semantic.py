import heapq
import sqlite3

import numpy as np

from repomind.embeddings import Vector

from repomind.storage import iter_vector_batches

from repomind.utils.vector_math import (
    cosine_similarity_batch
)

from .freshness import CandidateFilter


DEFAULT_BATCH_SIZE = 256


def rank_semantic(
    connection: sqlite3.Connection,
    query_vector: Vector,
    dimensions: int,
    candidate_filter: CandidateFilter,
    limit: int,
    batch_size: int = DEFAULT_BATCH_SIZE
) -> tuple[list[tuple[str, float]], int]:
    """Rank persisted source embeddings by cosine similarity."""

    if limit < 1:

        raise ValueError(
            "Candidate limit must be positive."
        )

    if batch_size < 1:

        raise ValueError(
            "Batch size must be positive."
        )

    candidates: list[tuple[float, str]] = []

    vectors_searched = 0

    for batch in iter_vector_batches(
        connection=connection,
        dimensions=dimensions,
        batch_size=batch_size
    ):

        documents = np.stack([
            record.vector
            for record in batch
        ])

        scores = cosine_similarity_batch(
            query_vector,
            documents
        )

        vectors_searched += len(batch)

        for record, score in zip(
            batch,
            scores,
            strict=True
        ):

            candidate = (
                float(score),
                record.chunk_id
            )

            if (
                len(candidates) >= limit
                and candidate <= candidates[0]
            ):
                continue

            if not candidate_filter.allows(
                record.file_path,
                record.content_hash
            ):
                continue

            if len(candidates) < limit:

                heapq.heappush(
                    candidates,
                    candidate
                )

            else:

                heapq.heapreplace(
                    candidates,
                    candidate
                )

    ranked = sorted(
        candidates,
        reverse=True
    )

    results = [
        (chunk_id, score)
        for score, chunk_id in ranked
    ]

    return results, vectors_searched