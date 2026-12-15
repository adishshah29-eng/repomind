import numpy as np

from numpy.typing import ArrayLike


def cosine_similarity(
    vector_a: ArrayLike,
    vector_b: ArrayLike
) -> float:
    """Calculate cosine similarity between two vectors."""

    a = np.asarray(vector_a, dtype=np.float64)
    b = np.asarray(vector_b, dtype=np.float64)

    if a.ndim != 1 or b.ndim != 1:

        raise ValueError(
            "Both inputs must be one-dimensional vectors."
        )

    if a.shape != b.shape:

        raise ValueError(
            "Vectors must have the same dimensions."
        )

    if not (
        np.all(np.isfinite(a))
        and np.all(np.isfinite(b))
    ):

        raise ValueError(
            "Vectors must contain finite numbers."
        )

    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)

    if norm_a == 0 or norm_b == 0:

        raise ValueError(
            "Cosine similarity is undefined "
            "for zero vectors."
        )

    similarity = np.dot(a, b) / (
        norm_a * norm_b
    )

    return float(
        np.clip(similarity, -1.0, 1.0)
    )