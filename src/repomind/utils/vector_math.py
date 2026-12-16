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

def cosine_similarity_batch(
    query_vector: ArrayLike,
    document_vectors: ArrayLike
) -> np.ndarray:
    """Compare one query against multiple document vectors."""

    query = np.asarray(
        query_vector,
        dtype=np.float64
    )

    documents = np.asarray(
        document_vectors,
        dtype=np.float64
    )

    if query.ndim != 1:

        raise ValueError(
            "Query must be one-dimensional."
        )

    if documents.ndim != 2:

        raise ValueError(
            "Document vectors must form a matrix."
        )

    if documents.shape[1] != query.shape[0]:

        raise ValueError(
            "Query and document dimensions do not match."
        )

    if not (
        np.all(np.isfinite(query))
        and np.all(np.isfinite(documents))
    ):

        raise ValueError(
            "Vectors contain invalid values."
        )

    query_norm = np.linalg.norm(query)

    document_norms = np.linalg.norm(
        documents,
        axis=1
    )

    if query_norm == 0 or np.any(document_norms == 0):

        raise ValueError(
            "Cosine similarity cannot use zero vectors."
        )

    dot_products = documents @ query

    similarities = dot_products / (
        document_norms * query_norm
    )

    return np.clip(
        similarities,
        -1.0,
        1.0
    )   