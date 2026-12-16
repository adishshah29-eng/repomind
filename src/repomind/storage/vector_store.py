import sqlite3

import numpy as np

from numpy.typing import ArrayLike

from repomind.embeddings.base import Vector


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