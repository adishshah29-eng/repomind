from contextlib import closing

import numpy as np
import pytest

from repomind.embeddings import EmbeddingProvider

from repomind.indexing import build_index

from repomind.retrieval import search_repository

from repomind.storage import connect_database


class FakeHybridProvider(EmbeddingProvider):
    """Lightweight embedding provider for automated tests."""

    def __init__(self):

        self.document_calls = 0
        self.query_calls = 0

    @property
    def model_name(self):

        return "test-hybrid-model"

    @property
    def dimension(self):

        return 3

    def embed_documents(self, documents):

        for document in documents:

            self.document_calls += 1

            yield np.array(
                [1, 0, 0],
                dtype=np.float32
            )

    def embed_query(self, query):

        self.query_calls += 1

        return np.array(
            [1, 0, 0],
            dtype=np.float32
        )


@pytest.fixture
def hybrid_repo(tmp_path):
    """Create and index a temporary repository."""

    src = tmp_path / "src"

    tests = tmp_path / "tests"

    src.mkdir()

    tests.mkdir()

    (src / "security.py").write_text(
        "def is_sensitive(path):\n"
        "    return path.endswith('.env')\n",
        encoding="utf-8"
    )

    (src / "payment.py").write_text(
        "def process_payment(amount):\n"
        "    return amount\n",
        encoding="utf-8"
    )

    (tests / "test_security.py").write_text(
        "def test_is_sensitive():\n"
        "    assert is_sensitive('.env')\n",
        encoding="utf-8"
    )

    (tmp_path / "README.md").write_text(
        "# Sensitive file exclusion\n\n"
        "The is_sensitive function excludes files.",
        encoding="utf-8"
    )

    provider = FakeHybridProvider()

    build_index(
        tmp_path,
        provider
    )

    return tmp_path, provider


def test_keyword_search_without_model(hybrid_repo):
    """Keyword retrieval must work without an embedding provider."""

    root, _ = hybrid_repo

    response = search_repository(
        root=root,
        query="process_payment",
        mode="keyword"
    )

    assert response.results

    assert response.vectors_searched == 0

    assert response.mode == "keyword"

    assert response.results[0].symbol == (
        "process_payment"
    )


def test_hybrid_symbol_search(hybrid_repo):
    """Exact function definitions should rank highly."""

    root, provider = hybrid_repo

    response = search_repository(
        root=root,
        query="is_sensitive",
        provider=provider,
        mode="hybrid",
        top_k=1
    )

    assert len(response.results) == 1

    assert response.results[0].symbol == (
        "is_sensitive"
    )

    assert response.score_type == "weighted_rrf"


def test_source_only_filter(hybrid_repo):
    """Exclude tests and documentation from hybrid results."""

    root, provider = hybrid_repo

    response = search_repository(
        root=root,
        query="sensitive files",
        provider=provider,
        source_only=True
    )

    assert response.results

    assert response.source_only is True

    assert all(
        result.file_path.startswith("src/")
        for result in response.results
    )


def test_stale_keyword_result_is_excluded(hybrid_repo):
    """Keyword retrieval must not return outdated source."""

    root, _ = hybrid_repo

    (root / "src" / "payment.py").write_text(
        "def refund_payment():\n"
        "    return True\n",
        encoding="utf-8"
    )

    response = search_repository(
        root=root,
        query="process_payment",
        mode="keyword"
    )

    assert all(
        result.file_path != "src/payment.py"
        for result in response.results
    )

    assert response.stale_files_skipped >= 1


def test_fts_stays_synchronized(hybrid_repo):
    """Deleted files must disappear from the FTS5 index."""

    root, provider = hybrid_repo

    (root / "src" / "payment.py").unlink()

    build_index(
        root,
        provider,
        rebuild=True
    )

    with closing(
        connect_database(
            root,
            read_only=True
        )
    ) as connection:

        chunk_count = connection.execute(
            "SELECT COUNT(*) FROM chunks"
        ).fetchone()[0]

        fts_count = connection.execute(
            "SELECT COUNT(*) FROM chunks_fts"
        ).fetchone()[0]

        deleted_entries = connection.execute(
            """
            SELECT COUNT(*)
            FROM chunks_fts
            WHERE file_path = ?
            """,
            ("src/payment.py",)
        ).fetchone()[0]

    assert chunk_count == fts_count

    assert deleted_entries == 0


def test_invalid_search_mode(hybrid_repo):
    """Unsupported retrieval modes should raise an error."""

    root, provider = hybrid_repo

    with pytest.raises(ValueError):

        search_repository(
            root=root,
            query="test",
            provider=provider,
            mode="unknown"
        )


def test_schema_v1_migration(hybrid_repo):
    """Existing schema v1 databases must upgrade to schema v2."""

    root, provider = hybrid_repo

    # Simulate an existing schema v1 database.

    with closing(
        connect_database(root)
    ) as connection:

        with connection:

            connection.execute(
                "DROP TRIGGER chunks_fts_insert"
            )

            connection.execute(
                "DROP TRIGGER chunks_fts_delete"
            )

            connection.execute(
                "DROP TRIGGER chunks_fts_update"
            )

            connection.execute(
                "DROP TABLE chunks_fts"
            )

            connection.execute(
                "PRAGMA user_version = 1"
            )

    build_index(
        root,
        provider,
        rebuild=True
    )

    with closing(
        connect_database(
            root,
            read_only=True
        )
    ) as connection:

        version = connection.execute(
            "PRAGMA user_version"
        ).fetchone()[0]

        chunk_count = connection.execute(
            "SELECT COUNT(*) FROM chunks"
        ).fetchone()[0]

        fts_count = connection.execute(
            "SELECT COUNT(*) FROM chunks_fts"
        ).fetchone()[0]

    assert version == 2

    assert chunk_count == fts_count

    response = search_repository(
        root=root,
        query="process_payment",
        mode="keyword"
    )

    assert response.results


def test_hybrid_does_not_reembed_documents(hybrid_repo):
    """Hybrid search must reuse stored document embeddings."""

    root, provider = hybrid_repo

    document_calls_before = provider.document_calls

    query_calls_before = provider.query_calls

    search_repository(
        root=root,
        query="is_sensitive",
        provider=provider,
        mode="hybrid"
    )

    assert (
        provider.document_calls
        == document_calls_before
    )

    assert (
        provider.query_calls
        == query_calls_before + 1
    )


def test_keyword_does_not_generate_embeddings(hybrid_repo):
    """Keyword search must not perform embedding inference."""

    root, provider = hybrid_repo

    document_calls_before = provider.document_calls

    query_calls_before = provider.query_calls

    search_repository(
        root=root,
        query="process_payment",
        provider=provider,
        mode="keyword"
    )

    assert (
        provider.document_calls
        == document_calls_before
    )

    assert (
        provider.query_calls
        == query_calls_before
    )


def test_hybrid_top_k_limit(hybrid_repo):
    """Hybrid retrieval must respect the requested result count."""

    root, provider = hybrid_repo

    response = search_repository(
        root=root,
        query="sensitive files",
        provider=provider,
        top_k=2,
        mode="hybrid"
    )

    assert len(response.results) == 2


def test_hybrid_results_are_unique(hybrid_repo):
    """Fusion must not return duplicate chunks."""

    root, provider = hybrid_repo

    response = search_repository(
        root=root,
        query="is_sensitive",
        provider=provider,
        mode="hybrid",
        top_k=10
    )

    chunk_ids = [
        result.chunk_id
        for result in response.results
    ]

    assert len(chunk_ids) == len(set(chunk_ids))


@pytest.mark.parametrize(
    "mode",
    [
        "semantic",
        "keyword",
        "hybrid"
    ]
)
def test_source_filter_across_all_modes(hybrid_repo, mode):
    """Source-only filtering must work for every search strategy."""

    root, provider = hybrid_repo

    response = search_repository(
        root=root,
        query="is_sensitive",
        provider=(
            None
            if mode == "keyword"
            else provider
        ),
        mode=mode,
        source_only=True,
        top_k=10
    )

    assert response.results

    assert all(
        result.file_path.startswith("src/")
        for result in response.results
    )


def test_newly_ignored_hybrid_result(hybrid_repo):
    """New ignore rules must take effect during retrieval."""

    root, provider = hybrid_repo

    (root / ".repomindignore").write_text(
        "src/security.py\n",
        encoding="utf-8"
    )

    response = search_repository(
        root=root,
        query="is_sensitive",
        provider=provider,
        mode="hybrid",
        top_k=10
    )

    assert all(
        result.file_path != "src/security.py"
        for result in response.results
    )


def test_empty_query_is_rejected(hybrid_repo):
    """Empty queries must be rejected before retrieval."""

    root, provider = hybrid_repo

    with pytest.raises(
        ValueError,
        match="empty"
    ):

        search_repository(
            root=root,
            query="   ",
            provider=provider,
            mode="hybrid"
        )