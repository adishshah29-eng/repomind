from pathlib import Path
from contextlib import closing
import heapq
import time

import numpy as np

from repomind.embeddings import EmbeddingProvider

from repomind.indexing.pipeline import CHUNKING_VERSION

from repomind.storage import (
    VECTOR_FORMAT,
    connect_database,
    validate_schema,
    get_index_status,
    iter_vector_batches,
    read_chunk
)

from repomind.utils.vector_math import (
    cosine_similarity_batch
)

from .models import SearchResult, SearchResponse

from .freshness import SourceFreshnessChecker


DEFAULT_TOP_K = 5
DEFAULT_BATCH_SIZE = 256


def semantic_search(
    root: Path,
    query: str,
    provider: EmbeddingProvider,
    top_k: int = DEFAULT_TOP_K,
    batch_size: int = DEFAULT_BATCH_SIZE
) -> SearchResponse:
    """Search a persisted repository using semantic similarity."""

    if not query.strip():

        raise ValueError(
            "Search query cannot be empty."
        )

    if top_k < 1:

        raise ValueError(
            "top_k must be positive."
        )

    if batch_size < 1:

        raise ValueError(
            "Batch size must be positive."
        )

    start_time = time.perf_counter()

    root = root.resolve()

    candidates: list[tuple[float, str]] = []

    stale_files: set[str] = set()

    vectors_searched = 0

    with closing(
        connect_database(
            root,
            read_only=True
        )
    ) as connection:

        # Keep reads consistent during this search.
        connection.execute("BEGIN")

        validate_schema(connection)

        status = get_index_status(connection)

        # Ensure the stored vectors and query model match.
        if status.model_name != provider.model_name:

            raise ValueError(
                f"Embedding model mismatch. "
                f"Index uses {status.model_name}, "
                f"provider uses {provider.model_name}."
            )

        if status.dimensions != provider.dimension:

            raise ValueError(
                "Embedding dimensions do not match."
            )

        if status.vector_format != VECTOR_FORMAT:

            raise ValueError(
                "Unsupported stored vector format."
            )

        if status.chunking_version != CHUNKING_VERSION:

            raise ValueError(
                "Chunking version mismatch. "
                "Rebuild the repository index."
            )

        freshness = SourceFreshnessChecker(root)

        query_vector = provider.embed_query(query)

        for batch in iter_vector_batches(
            connection=connection,
            dimensions=status.dimensions,
            batch_size=batch_size
        ):

            document_vectors = np.stack([
                record.vector
                for record in batch
            ])

            scores = cosine_similarity_batch(
                query_vector,
                document_vectors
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

                # Ignore candidates that cannot enter top-K.
                if (
                    len(candidates) >= top_k
                    and candidate <= candidates[0]
                ):

                    continue

                # Never return known stale source locations.
                if not freshness.is_fresh(
                    record.file_path,
                    record.content_hash
                ):

                    stale_files.add(
                        record.file_path
                    )

                    continue

                if len(candidates) < top_k:

                    heapq.heappush(
                        candidates,
                        candidate
                    )

                else:

                    heapq.heapreplace(
                        candidates,
                        candidate
                    )

        ranked_candidates = sorted(
            candidates,
            reverse=True
        )

        results = []

        for score, chunk_id in ranked_candidates:

            chunk = read_chunk(
                connection,
                chunk_id
            )

            results.append(
                SearchResult(
                    chunk_id=chunk.id,
                    file_path=chunk.file_path,
                    language=chunk.language,
                    symbol=chunk.symbol,
                    kind=chunk.kind,
                    start_line=chunk.start_line,
                    end_line=chunk.end_line,
                    content=chunk.content,
                    score=score
                )
            )

        connection.rollback()

    duration_ms = (
        time.perf_counter() - start_time
    ) * 1000

    return SearchResponse(
        query=query,
        model_name=status.model_name,
        indexed_at=status.indexed_at,
        results=results,
        vectors_searched=vectors_searched,
        stale_files_skipped=len(stale_files),
        duration_ms=duration_ms
    )