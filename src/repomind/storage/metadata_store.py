import sqlite3

from dataclasses import dataclass

from repomind.core import Chunk
from repomind.scanner import FileInfo


@dataclass(frozen=True)
class IndexStatus:
    """Summary of a persisted repository index."""

    files: int
    chunks: int
    embeddings: int

    model_name: str
    dimensions: int

    vector_format: str
    chunking_version: int

    indexed_at: str
    skipped_files: int


def insert_file(
    connection: sqlite3.Connection,
    file: FileInfo,
    content_hash: str
) -> None:
    """Store repository file metadata."""

    connection.execute(
        """
        INSERT INTO files (
            path,
            language,
            size,
            content_hash
        )
        VALUES (?, ?, ?, ?)
        """,
        (
            file.path,
            file.language,
            file.size,
            content_hash
        )
    )


def insert_chunk(
    connection: sqlite3.Connection,
    chunk: Chunk
) -> None:
    """Store a source code chunk."""

    connection.execute(
        """
        INSERT INTO chunks (
            id,
            file_path,
            language,
            symbol,
            kind,
            start_line,
            end_line,
            content
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            chunk.id,
            chunk.file_path,
            chunk.language,
            chunk.symbol,
            chunk.kind,
            chunk.start_line,
            chunk.end_line,
            chunk.content
        )
    )


def save_index_metadata(
    connection: sqlite3.Connection,
    model_name: str,
    dimensions: int,
    vector_format: str,
    chunking_version: int,
    indexed_at: str,
    skipped_files: int
) -> None:
    """Record the configuration of the completed index."""

    connection.execute(
        """
        INSERT OR REPLACE INTO index_metadata (
            id,
            model_name,
            dimensions,
            vector_format,
            chunking_version,
            indexed_at,
            skipped_files
        )
        VALUES (1, ?, ?, ?, ?, ?, ?)
        """,
        (
            model_name,
            dimensions,
            vector_format,
            chunking_version,
            indexed_at,
            skipped_files
        )
    )


def get_index_status(
    connection: sqlite3.Connection
) -> IndexStatus:
    """Return index metadata and record counts."""

    row = connection.execute(
        """
        SELECT
            model_name,
            dimensions,
            vector_format,
            chunking_version,
            indexed_at,
            skipped_files,

            (SELECT COUNT(*) FROM files)
                AS files,

            (SELECT COUNT(*) FROM chunks)
                AS chunks,

            (SELECT COUNT(*) FROM embeddings)
                AS embeddings

        FROM index_metadata

        WHERE id = 1
        """
    ).fetchone()

    if row is None:

        raise RuntimeError(
            "No completed repository index found."
        )

    return IndexStatus(
        files=row["files"],
        chunks=row["chunks"],
        embeddings=row["embeddings"],
        model_name=row["model_name"],
        dimensions=row["dimensions"],
        vector_format=row["vector_format"],
        chunking_version=row["chunking_version"],
        indexed_at=row["indexed_at"],
        skipped_files=row["skipped_files"]
    )

def get_file_hashes(
    connection: sqlite3.Connection
) -> dict[str, str]:
    """Return indexed file paths and their stored hashes."""

    rows = connection.execute(
        """
        SELECT
            path,
            content_hash
        FROM files
        """
    ).fetchall()

    return {
        row["path"]: row["content_hash"]
        for row in rows
    }


def delete_indexed_file(
    connection: sqlite3.Connection,
    file_path: str
) -> None:
    """Remove a file and its dependent index records."""

    connection.execute(
        """
        DELETE FROM files
        WHERE path = ?
        """,
        (file_path,)
    )    