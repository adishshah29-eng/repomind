import numpy as np
import pytest

from repomind.embeddings import EmbeddingProvider

from repomind.indexing import build_index

from repomind.retrieval import semantic_search


class FakeSearchProvider(EmbeddingProvider):

    def __init__(self):

        self.document_calls = 0

    @property
    def model_name(self):

        return "test-search-model"

    @property
    def dimension(self):

        return 3

    def embed_documents(self, documents):

        for document in documents:

            self.document_calls += 1

            if "auth.py" in document:

                yield np.array(
                    [1, 0, 0],
                    dtype=np.float32
                )

            elif "payment.py" in document:

                yield np.array(
                    [0, 1, 0],
                    dtype=np.float32
                )

            else:

                yield np.array(
                    [0, 0, 1],
                    dtype=np.float32
                )

    def embed_query(self, query):

        if "payment" in query.lower():

            return np.array(
                [0, 1, 0],
                dtype=np.float32
            )

        return np.array(
            [1, 0, 0],
            dtype=np.float32
        )


class DifferentModelProvider(FakeSearchProvider):

    @property
    def model_name(self):

        return "different-model"


@pytest.fixture
def indexed_repo(tmp_path):

    (tmp_path / "auth.py").write_text(
        "def login():\n"
        "    return True\n",
        encoding="utf-8"
    )

    (tmp_path / "payment.py").write_text(
        "def pay():\n"
        "    return True\n",
        encoding="utf-8"
    )

    (tmp_path / "dashboard.py").write_text(
        "def render():\n"
        "    return True\n",
        encoding="utf-8"
    )

    provider = FakeSearchProvider()

    build_index(
        tmp_path,
        provider
    )

    return tmp_path, provider


def test_semantic_search(indexed_repo):

    root, provider = indexed_repo

    response = semantic_search(
        root,
        "Find authentication",
        provider,
        top_k=2
    )

    assert len(response.results) == 2

    assert response.results[0].file_path == "auth.py"

    assert response.results[0].symbol == "login"

    assert response.results[0].score == pytest.approx(1.0)

    assert response.vectors_searched == 3


def test_search_does_not_reembed_documents(indexed_repo):

    root, provider = indexed_repo

    calls_before = provider.document_calls

    semantic_search(
        root,
        "Find authentication",
        provider
    )

    assert provider.document_calls == calls_before


def test_top_k_limit(indexed_repo):

    root, provider = indexed_repo

    response = semantic_search(
        root,
        "Find authentication",
        provider,
        top_k=1,
        batch_size=1
    )

    assert len(response.results) == 1

    assert response.results[0].file_path == "auth.py"


def test_model_mismatch(indexed_repo):

    root, provider = indexed_repo

    with pytest.raises(
        ValueError,
        match="model mismatch"
    ):

        semantic_search(
            root,
            "Find authentication",
            DifferentModelProvider()
        )


def test_changed_source_is_skipped(indexed_repo):

    root, provider = indexed_repo

    (root / "auth.py").write_text(
        "def logout():\n"
        "    return False\n",
        encoding="utf-8"
    )

    response = semantic_search(
        root,
        "Find authentication",
        provider,
        top_k=3
    )

    paths = [
        result.file_path
        for result in response.results
    ]

    assert "auth.py" not in paths

    assert response.stale_files_skipped == 1


def test_deleted_source_is_skipped(indexed_repo):

    root, provider = indexed_repo

    (root / "auth.py").unlink()

    response = semantic_search(
        root,
        "Find authentication",
        provider,
        top_k=3
    )

    assert all(
        result.file_path != "auth.py"
        for result in response.results
    )


def test_newly_ignored_source_is_skipped(indexed_repo):

    root, provider = indexed_repo

    (root / ".repomindignore").write_text(
        "auth.py\n",
        encoding="utf-8"
    )

    response = semantic_search(
        root,
        "Find authentication",
        provider,
        top_k=3
    )

    assert all(
        result.file_path != "auth.py"
        for result in response.results
    )


def test_search_without_index(tmp_path):

    with pytest.raises(FileNotFoundError):

        semantic_search(
            tmp_path,
            "Find authentication",
            FakeSearchProvider()
        )


def test_source_content_and_lines(indexed_repo):

    root, provider = indexed_repo

    response = semantic_search(
        root,
        "Find authentication",
        provider,
        top_k=1
    )

    result = response.results[0]

    lines = (
        root / result.file_path
    ).read_text(
        encoding="utf-8"
    ).splitlines()

    expected = "\n".join(
        lines[
            result.start_line - 1:
            result.end_line
        ]
    )

    assert result.content == expected