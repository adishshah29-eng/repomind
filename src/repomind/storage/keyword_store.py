import sqlite3
from collections.abc import Iterator


def iter_keyword_matches(
    connection: sqlite3.Connection,
    match_query: str
) -> Iterator[sqlite3.Row]:
    """Return matching source chunks ranked by BM25."""

    cursor = connection.execute(
        """
        SELECT
            chunks.id AS chunk_id,
            chunks.file_path,
            chunks.symbol,
            files.content_hash,

            bm25(
                chunks_fts,
                0.0,
                2.0,
                5.0,
                1.0
            ) AS bm25_score

        FROM chunks_fts

        JOIN chunks
            ON chunks.id = chunks_fts.chunk_id

        JOIN files
            ON files.path = chunks.file_path

        WHERE chunks_fts MATCH ?

        ORDER BY bm25_score ASC, chunks.id ASC
        """,
        (match_query,)
    )

    try:

        yield from cursor

    finally:

        cursor.close()


def iter_symbol_matches(
    connection: sqlite3.Connection,
    query: str
) -> Iterator[sqlite3.Row]:
    """Read named source chunks for exact symbol matching."""

    cursor = connection.execute(
        """
        SELECT
            chunks.id AS chunk_id,
            chunks.file_path,
            chunks.symbol,
            files.content_hash

        FROM chunks

        JOIN files
            ON files.path = chunks.file_path

        WHERE chunks.symbol IS NOT NULL

        ORDER BY
            CASE
                WHEN lower(chunks.symbol) = ?
                THEN 0
                ELSE 1
            END,
            length(chunks.symbol),
            chunks.id
        """,
        (query.lower(),)
    )

    try:

        yield from cursor

    finally:

        cursor.close()