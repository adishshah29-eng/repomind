import numpy as np
import pytest

from repomind.embeddings import (
    LocalEmbeddingProvider,
    create_embedding_provider,
)

from repomind.utils.vector_math import cosine_similarity


def test_identical_vectors():
    vector = np.array([1, 2, 3])

    assert cosine_similarity(
        vector, vector
    ) == pytest.approx(1.0)


def test_orthogonal_vectors():
    assert cosine_similarity(
        [1, 0], [0, 1]
    ) == pytest.approx(0.0)


def test_opposite_vectors():
    assert cosine_similarity(
        [1, 0], [-1, 0]
    ) == pytest.approx(-1.0)


def test_different_dimensions():
    with pytest.raises(ValueError):
        cosine_similarity(
            [1, 2], [1, 2, 3]
        )


def test_zero_vector():
    with pytest.raises(ValueError):
        cosine_similarity(
            [0, 0], [1, 1]
        )


def test_invalid_vector():
    with pytest.raises(ValueError):
        cosine_similarity(
            [np.nan, 1], [1, 1]
        )


def test_provider_factory():
    provider = create_embedding_provider()

    assert isinstance(
        provider,
        LocalEmbeddingProvider
    )


def test_unsupported_provider():
    with pytest.raises(ValueError):
        create_embedding_provider(
            provider="unknown"
        )


def test_lazy_loading():
    provider = LocalEmbeddingProvider()

    assert provider._model is None


def test_offline_default():
    provider = LocalEmbeddingProvider()

    assert provider.offline is True


def test_invalid_batch_size():
    with pytest.raises(ValueError):
        LocalEmbeddingProvider(batch_size=0)


def test_empty_query():
    provider = LocalEmbeddingProvider()

    with pytest.raises(ValueError):
        provider.embed_query("")


def test_model_dimensions():
    provider = LocalEmbeddingProvider()

    assert provider.dimension == 384


def test_mock_document_embeddings(monkeypatch):

    class FakeModel:

        def passage_embed(self, documents, **kwargs):

            for document in documents:
                yield np.ones(
                    384,
                    dtype=np.float32
                )

    provider = LocalEmbeddingProvider()

    monkeypatch.setattr(
        provider,
        "_model",
        FakeModel()
    )

    results = list(
        provider.embed_documents([
            "first document",
            "second document"
        ])
    )

    assert len(results) == 2
    assert results[0].shape == (384,)
    assert results[0].dtype == np.float32


def test_mock_query_embedding(monkeypatch):

    class FakeModel:

        def query_embed(self, query, **kwargs):

            yield np.ones(
                384,
                dtype=np.float32
            )

    provider = LocalEmbeddingProvider()

    monkeypatch.setattr(
        provider,
        "_model",
        FakeModel()
    )

    result = provider.embed_query(
        "Find authentication code"
    )

    assert result.shape == (384,)
    assert result.dtype == np.float32