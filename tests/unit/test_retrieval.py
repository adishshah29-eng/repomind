import numpy as np
import pytest

from repomind.utils.vector_math import (
    cosine_similarity,
    cosine_similarity_batch
)


def test_batch_similarity():

    query = [1, 0]

    documents = [
        [1, 0],
        [0, 1],
        [-1, 0]
    ]

    scores = cosine_similarity_batch(
        query,
        documents
    )

    np.testing.assert_allclose(
        scores,
        [1.0, 0.0, -1.0]
    )


def test_batch_matches_individual_similarity():

    query = [1, 2, 3]

    documents = [
        [3, 2, 1],
        [1, 2, 3],
        [2, 3, 4]
    ]

    batch_scores = cosine_similarity_batch(
        query,
        documents
    )

    individual_scores = [
        cosine_similarity(query, document)
        for document in documents
    ]

    np.testing.assert_allclose(
        batch_scores,
        individual_scores
    )


def test_invalid_batch_dimensions():

    with pytest.raises(ValueError):

        cosine_similarity_batch(
            [1, 2],
            [[1, 2, 3]]
        )


def test_batch_rejects_zero_vectors():

    with pytest.raises(ValueError):

        cosine_similarity_batch(
            [1, 0],
            [[0, 0]]
        )


def test_batch_rejects_nan():

    with pytest.raises(ValueError):

        cosine_similarity_batch(
            [1, 0],
            [[np.nan, 1]]
        )


def test_batch_requires_matrix():

    with pytest.raises(ValueError):

        cosine_similarity_batch(
            [1, 0],
            [1, 0]
        )