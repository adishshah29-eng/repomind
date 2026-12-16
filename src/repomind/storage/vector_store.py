import sqlite3
import numpy as np
from numpy.typing import ArrayLike
from repomind.embeddings.base import Vector
from dataclasses import dataclass
from collections.abc import Iterator
from repomind.core import Chunk

VECTOR_FORMAT = "float32-le"


def serialize_vector(
    vector: ArrayLike,
    dimensions: int
) -> bytes:
    """Convert an embedding into binary Float32 data."""

    if dimensions < 1:

        raise ValueError(
            "Dimensions must be positive."
        )

    array = np.asarray(
        vector,
        dtype="<f4"
    )

    if array.shape != (dimensions,):

        raise ValueError(
            f"Expected vector shape ({dimensions},), "
            f"received {array.shape}."
        )

    if not np.all(np.isfinite(array)):

        raise ValueError(
            "Vector contains invalid values."
        )

    if not np.any(array):

        raise ValueError(
            "Cannot store a zero vector."
        )

    return array.tobytes()


def deserialize_vector(
    data: bytes,
    dimensions: int
) -> Vector:
    """Reconstruct a NumPy vector from binary data."""

    if dimensions < 1:

        raise ValueError(
            "Dimensions must be positive."
        )

    expected_size = dimensions * 4

    if len(data) != expected_size:

        raise ValueError(
            f"Invalid vector byte length. "
            f"Expected {expected_size}, "
            f"received {len(data)}."
        )

    vector = np.frombuffer(
        data,
        dtype="<f4"
    ).astype(
        np.float32,
        copy=True
    )

    if not np.all(np.isfinite(vector)):

        raise ValueError(
            "Stored vector contains invalid values."
        )

    if not np.any(vector):

        raise ValueError(
            "Stored vector is a zero vector."
        )

    return vector


def insert_embedding(
    connection: sqlite3.Connection,
    chunk_id: str,
    vector: ArrayLike,
    dimensions: int
) -> None:
    """Store an embedding in the database."""

    binary_vector = serialize_vector(
        vector,
        dimensions
    )

    connection.execute(
        """
        INSERT INTO embeddings (
            chunk_id,
            vector
        )
        VALUES (?, ?)
        """,
        (
            chunk_id,
            sqlite3.Binary(binary_vector)
        )
    )
@dataclass(frozen=True)
class VectorRecord:
    """A stored vector and its associated source metadata."""

    chunk_id: str
    file_path: str
    content_hash: str
    vector: Vector


def iter_vector_batches(
    connection: sqlite3.Connection,
    dimensions: int,
    batch_size: int = 256
) -> Iterator[list[VectorRecord]]:
    """Read stored embeddings in memory-efficient batches."""

    if batch_size < 1:
        raise ValueError(
            "Batch size must be positive."
        )

    cursor = connection.execute(
        """
        SELECT
            embeddings.chunk_id,
            embeddings.vector,
            chunks.file_path,
            files.content_hash

        FROM embeddings

        JOIN chunks
            ON embeddings.chunk_id = chunks.id

        JOIN files
            ON chunks.file_path = files.path

        ORDER BY embeddings.chunk_id
        """
    )

    try:

        while True:

            rows = cursor.fetchmany(batch_size)

            if not rows:
                break

            batch = []

            for row in rows:

                record = VectorRecord(
                    chunk_id=row["chunk_id"],
                    file_path=row["file_path"],
                    content_hash=row["content_hash"],
                    vector=deserialize_vector(
                        row["vector"],
                        dimensions
                    )
                )

                batch.append(record)

            yield batch

    finally:

        cursor.close()


def read_chunk(
    connection: sqlite3.Connection,
    chunk_id: str
) -> Chunk:
    """Retrieve a complete source chunk by its identifier."""

    row = connection.execute(
        """
        SELECT
            id,
            file_path,
            language,
            symbol,
            kind,
            start_line,
            end_line,
            content

        FROM chunks

        WHERE id = ?
        """,
        (chunk_id,)
    ).fetchone()

    if row is None:

        raise LookupError(
            f"Chunk not found: {chunk_id}"
        )

    return Chunk(
        id=row["id"],
        file_path=row["file_path"],
        language=row["language"],
        symbol=row["symbol"],
        kind=row["kind"],
        start_line=row["start_line"],
        end_line=row["end_line"],
        content=row["content"]
    )    