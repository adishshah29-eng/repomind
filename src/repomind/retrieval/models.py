from dataclasses import dataclass


@dataclass(frozen=True)
class SearchResult:
    """A relevant source code chunk returned by retrieval."""

    chunk_id: str
    file_path: str
    language: str
    symbol: str | None
    kind: str

    start_line: int
    end_line: int

    content: str
    score: float


@dataclass(frozen=True)
class SearchResponse:
    """Complete response from a repository search."""

    query: str
    model_name: str
    indexed_at: str

    results: list[SearchResult]

    vectors_searched: int
    stale_files_skipped: int

    duration_ms: float

    mode: str = "semantic"

    score_type: str = "cosine_similarity"

    source_only: bool = False