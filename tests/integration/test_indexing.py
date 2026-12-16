from contextlib import closing

import numpy as np
import pytest

from repomind.embeddings import (
    EmbeddingProvider
)

from repomind.indexing import (
    build_index,
    read_index_status
)

from repomind.storage import (
    connect_database,
    get_database_path
)


class FakeEmbeddingProvider(EmbeddingProvider):
    """Lightweight provider for automated testing."""

    @property
    def model_name(self):

        return "test-model"

    @property
    def dimension(self):

        return 384

    def embed_documents(self, documents):

        for document in documents:

            yield np.ones(
                384,
                dtype=np.float32
            )

    def embed_query(self, query):

        return np.ones(
            384,
            dtype=np.float32
        )


class BrokenEmbeddingProvider(
    FakeEmbeddingProvider
):

    def embed_documents(self, documents):

        raise RuntimeError(
            "Simulated model failure."
        )


def test_build_repository_index(tmp_path):

    (tmp_path / "auth.py").write_text(
        "def login():\n"
        "    return True\n",
        encoding="utf-8"
    )

    result = build_index(
        tmp_path,
        FakeEmbeddingProvider()
    )

    assert result.files == 1
    assert result.chunks == 1
    assert result.embeddings == 1

    assert get_database_path(
        tmp_path
    ).exists()


def test_index_persists(tmp_path):

    (tmp_path / "auth.py").write_text(
        "def login():\n"
        "    return True\n",
        encoding="utf-8"
    )

    build_index(
        tmp_path,
        FakeEmbeddingProvider()
    )

    status = read_index_status(tmp_path)

    assert status.files == 1
    assert status.embeddings == 1

    assert status.dimensions == 384


def test_rebuild_removes_deleted_files(tmp_path):

    first = tmp_path / "auth.py"
    second = tmp_path / "payment.py"

    first.write_text(
        "def login():\n    pass"
    )

    second.write_text(
        "def pay():\n    pass"
    )

    build_index(
        tmp_path,
        FakeEmbeddingProvider()
    )

    second.unlink()

    result = build_index(
        tmp_path,
        FakeEmbeddingProvider(),
        rebuild=True
    )

    assert result.files == 1
    assert result.chunks == 1
    assert result.embeddings == 1

    with closing(
        connect_database(
            tmp_path,
            read_only=True
        )
    ) as connection:

        paths = connection.execute(
            "SELECT path FROM files"
        ).fetchall()

    assert [row["path"] for row in paths] == [
        "auth.py"
    ]


def test_failed_rebuild_preserves_index(tmp_path):

    source = tmp_path / "auth.py"

    source.write_text(
        "def login():\n    return True"
    )

    original = build_index(
        tmp_path,
        FakeEmbeddingProvider()
    )

    source.write_text(
        "def logout():\n    return False"
    )

    with pytest.raises(RuntimeError):

        build_index(
            tmp_path,
            BrokenEmbeddingProvider(),
            rebuild=True
        )

    restored = read_index_status(tmp_path)

    assert restored == original

    with closing(
        connect_database(
            tmp_path,
            read_only=True
        )
    ) as connection:

        row = connection.execute(
            "SELECT symbol FROM chunks"
        ).fetchone()

    assert row["symbol"] == "login"


def test_duplicate_initialization(tmp_path):

    build_index(
        tmp_path,
        FakeEmbeddingProvider()
    )

    with pytest.raises(RuntimeError):

        build_index(
            tmp_path,
            FakeEmbeddingProvider()
        )


def test_status_without_index(tmp_path):

    with pytest.raises(FileNotFoundError):

        read_index_status(tmp_path)

    assert not get_database_path(
        tmp_path
    ).exists()