from pathlib import Path
from contextlib import closing
import time

from repomind.embeddings import EmbeddingProvider

from repomind.indexing.pipeline import CHUNKING_VERSION

from repomind.storage import (
    VECTOR_FORMAT,
    connect_database,
    validate_schema,
    get_index_status,
    read_chunk
)

from .models import (
    SearchResult,
    SearchResponse
)

from .freshness import CandidateFilter

from .semantic import rank_semantic

from .keyword import (
    rank_keyword,
    rank_symbols
)

from .hybrid import fuse_search_results


SUPPORTED_MODES = {
    "semantic",
    "keyword",
    "hybrid",
}

DEFAULT_TOP_K = 5

DEFAULT_BATCH_SIZE = 256


def search_repository(
    root: Path,
    query: str,
    provider: EmbeddingProvider | None = None,
    top_k: int = DEFAULT_TOP_K,
    batch_size: int = DEFAULT_BATCH_SIZE,
    mode: str = "hybrid",
    source_only: bool = False
) -> SearchResponse:
    """Search an indexed repository using the selected strategy."""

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

    if mode not in SUPPORTED_MODES:

        raise ValueError(
            f"Unsupported search mode: {mode}"
        )

    if (
        mode in {"semantic", "hybrid"}
        and provider is None
    ):

        raise ValueError(
            "An embedding provider is required."
        )

    start_time = time.perf_counter()

    root = root.resolve()

    vectors_searched = 0

    candidate_limit = max(
        30,
        top_k * 4
    )

    results = []

    with closing(
        connect_database(
            root,
            read_only=True
        )
    ) as connection:

        connection.execute("BEGIN")

        validate_schema(connection)

        status = get_index_status(connection)

        if status.chunking_version != CHUNKING_VERSION:

            raise ValueError(
                "Chunking version mismatch. "
                "Rebuild the repository index."
            )

        candidate_filter = CandidateFilter(
            root,
            source_only=source_only
        )

        semantic_results = []

        keyword_results = []

        symbol_results = []

        # SEMANTIC RETRIEVAL

        if mode in {"semantic", "hybrid"}:

            assert provider is not None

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

            query_vector = provider.embed_query(query)

            (
                semantic_results,
                vectors_searched
            ) = rank_semantic(
                connection=connection,
                query_vector=query_vector,
                dimensions=status.dimensions,
                candidate_filter=candidate_filter,
                limit=(
                    top_k
                    if mode == "semantic"
                    else candidate_limit
                ),
                batch_size=batch_size
            )

        # KEYWORD RETRIEVAL

        if mode in {"keyword", "hybrid"}:

            keyword_results = rank_keyword(
                connection=connection,
                query=query,
                candidate_filter=candidate_filter,
                limit=(
                    top_k
                    if mode == "keyword"
                    else candidate_limit
                )
            )

        # SYMBOL RETRIEVAL

        if mode == "hybrid":

            symbol_results = rank_symbols(
                connection=connection,
                query=query,
                candidate_filter=candidate_filter,
                limit=candidate_limit
            )

        # FINAL RANKING

        if mode == "semantic":

            ranked_results = semantic_results

            score_type = "cosine_similarity"

        elif mode == "keyword":

            ranked_results = keyword_results

            score_type = "negative_bm25"

        else:

            ranked_results = fuse_search_results(
                semantic_ids=[
                    chunk_id
                    for chunk_id, _ in semantic_results
                ],
                keyword_ids=[
                    chunk_id
                    for chunk_id, _ in keyword_results
                ],
                symbol_ids=symbol_results
            )

            score_type = "weighted_rrf"

        # LOAD FULL SOURCE ONLY FOR FINAL RESULTS

        for chunk_id, score in ranked_results[:top_k]:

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
        stale_files_skipped=len(
            candidate_filter.stale_files
        ),
        duration_ms=duration_ms,
        mode=mode,
        score_type=score_type,
        source_only=source_only
    )


def semantic_search(
    root: Path,
    query: str,
    provider: EmbeddingProvider,
    top_k: int = DEFAULT_TOP_K,
    batch_size: int = DEFAULT_BATCH_SIZE,
    source_only: bool = False
) -> SearchResponse:
    """Backward-compatible semantic search interface."""

    return search_repository(
        root=root,
        query=query,
        provider=provider,
        top_k=top_k,
        batch_size=batch_size,
        mode="semantic",
        source_only=source_only
    )