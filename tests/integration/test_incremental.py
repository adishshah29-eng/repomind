from contextlib import closing

import numpy as np
import pytest

from repomind.embeddings import EmbeddingProvider

from repomind.indexing import (
    build_index,
    refresh_index,
    read_index_status
)

from repomind.storage import connect_database

from repomind.retrieval import search_repository


class CountingProvider(EmbeddingProvider):
    """Fake embedding provider that tracks generated embeddings."""

    def __init__(self):

        self.document_calls = 0
        self.query_calls = 0
        self.fail = False

    @property
    def model_name(self):

        return "incremental-test-model"

    @property
    def dimension(self):

        return 3

    def embed_documents(self, documents):

        for document in documents:

            if self.fail:

                raise RuntimeError(
                    "Simulated embedding failure."
                )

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


class DifferentProvider(CountingProvider):

    @property
    def model_name(self):

        return "different-model"


class DifferentDimensionsProvider(CountingProvider):

    @property
    def dimension(self):

        return 5


@pytest.fixture
def indexed_repo(tmp_path):
    """Create a temporary indexed repository."""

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

    provider = CountingProvider()

    build_index(
        tmp_path,
        provider
    )

    return tmp_path, provider


def test_unchanged_files_reuse_embeddings(indexed_repo):
    """Unchanged files must not generate new embeddings."""

    root, provider = indexed_repo

    before = provider.document_calls

    result = refresh_index(
        root,
        provider
    )

    assert result.unchanged_files == 2

    assert result.changed_files == 0

    assert result.generated_embeddings == 0

    assert result.reused_embeddings == 2

    assert provider.document_calls == before


def test_modified_file_is_reembedded(indexed_repo):
    """Only modified files should generate new embeddings."""

    root, provider = indexed_repo

    (root / "auth.py").write_text(
        "def logout():\n"
        "    return False\n",
        encoding="utf-8"
    )

    before = provider.document_calls

    result = refresh_index(
        root,
        provider
    )

    assert result.modified_files == 1

    assert result.unchanged_files == 1

    assert result.generated_embeddings == 1

    assert result.reused_embeddings == 1

    assert provider.document_calls == before + 1


def test_new_file_is_indexed(indexed_repo):
    """New files must be added to the index."""

    root, provider = indexed_repo

    (root / "dashboard.py").write_text(
        "def render():\n"
        "    return True\n",
        encoding="utf-8"
    )

    result = refresh_index(
        root,
        provider
    )

    assert result.added_files == 1

    assert result.status.files == 3

    assert result.generated_embeddings == 1

    assert result.reused_embeddings == 2


def test_deleted_file_is_removed(indexed_repo):
    """Deleted files must be removed from the index."""

    root, provider = indexed_repo

    (root / "payment.py").unlink()

    result = refresh_index(
        root,
        provider
    )

    assert result.removed_files == 1

    assert result.generated_embeddings == 0

    assert result.status.files == 1

    assert result.status.chunks == 1

    assert result.status.embeddings == 1


def test_renamed_file(indexed_repo):
    """Renaming a file should remove the old path and add the new one."""

    root, provider = indexed_repo

    (root / "auth.py").rename(
        root / "authentication.py"
    )

    result = refresh_index(
        root,
        provider
    )

    assert result.added_files == 1

    assert result.removed_files == 1

    assert result.unchanged_files == 1

    assert result.generated_embeddings == 1

    assert result.status.files == 2

    with closing(
        connect_database(
            root,
            read_only=True
        )
    ) as connection:

        rows = connection.execute(
            "SELECT path FROM files"
        ).fetchall()

    paths = {
        row["path"]
        for row in rows
    }

    assert "auth.py" not in paths

    assert "authentication.py" in paths


def test_newly_ignored_file_is_removed(indexed_repo):
    """New ignore rules must remove previously indexed files."""

    root, provider = indexed_repo

    (root / ".repomindignore").write_text(
        "auth.py\n",
        encoding="utf-8"
    )

    result = refresh_index(
        root,
        provider
    )

    assert result.removed_files == 1

    assert result.status.files == 1

    assert result.generated_embeddings == 0


def test_fts_remains_synchronized(indexed_repo):
    """FTS5 must reflect modified source chunks."""

    root, provider = indexed_repo

    (root / "auth.py").write_text(
        "def logout():\n"
        "    return False\n",
        encoding="utf-8"
    )

    refresh_index(
        root,
        provider
    )

    with closing(
        connect_database(
            root,
            read_only=True
        )
    ) as connection:

        chunks = connection.execute(
            "SELECT COUNT(*) FROM chunks"
        ).fetchone()[0]

        fts_entries = connection.execute(
            "SELECT COUNT(*) FROM chunks_fts"
        ).fetchone()[0]

        old_symbol = connection.execute(
            """
            SELECT COUNT(*)
            FROM chunks_fts
            WHERE symbol = ?
            """,
            ("login",)
        ).fetchone()[0]

        new_symbol = connection.execute(
            """
            SELECT COUNT(*)
            FROM chunks_fts
            WHERE symbol = ?
            """,
            ("logout",)
        ).fetchone()[0]

    assert chunks == fts_entries

    assert old_symbol == 0

    assert new_symbol == 1


def test_failed_refresh_preserves_index(indexed_repo):
    """A failed refresh must preserve the previous valid index."""

    root, provider = indexed_repo

    before = read_index_status(root)

    (root / "auth.py").write_text(
        "def logout():\n"
        "    return False\n",
        encoding="utf-8"
    )

    provider.fail = True

    with pytest.raises(
        RuntimeError,
        match="Simulated embedding failure"
    ):

        refresh_index(
            root,
            provider
        )

    after = read_index_status(root)

    assert before == after

    with closing(
        connect_database(
            root,
            read_only=True
        )
    ) as connection:

        symbol = connection.execute(
            """
            SELECT symbol
            FROM chunks
            WHERE file_path = ?
            """,
            ("auth.py",)
        ).fetchone()[0]

        fts_symbol = connection.execute(
            """
            SELECT symbol
            FROM chunks_fts
            WHERE file_path = ?
            """,
            ("auth.py",)
        ).fetchone()[0]

    assert symbol == "login"

    assert fts_symbol == "login"


def test_model_mismatch_requires_rebuild(indexed_repo):
    """Incompatible embedding models must not be mixed."""

    root, _ = indexed_repo

    with pytest.raises(
        ValueError,
        match="model mismatch"
    ):

        refresh_index(
            root,
            DifferentProvider()
        )


def test_dimension_mismatch_requires_rebuild(indexed_repo):
    """Different embedding dimensions must be rejected."""

    root, _ = indexed_repo

    with pytest.raises(
        ValueError,
        match="dimensions mismatch"
    ):

        refresh_index(
            root,
            DifferentDimensionsProvider()
        )


def test_unchanged_index_preserves_timestamp(indexed_repo):
    """A no-change refresh should preserve index metadata."""

    root, provider = indexed_repo

    before = read_index_status(root)

    result = refresh_index(
        root,
        provider
    )

    assert (
        result.status.indexed_at
        == before.indexed_at
    )


def test_invalid_text_file_is_removed(indexed_repo):
    """Invalid text files must not retain stale index records."""

    root, provider = indexed_repo

    (root / "auth.py").write_bytes(
        b"\xff\xfe\x00\x00"
    )

    result = refresh_index(
        root,
        provider
    )

    assert result.skipped_files == 1

    assert result.removed_files == 1

    assert result.status.files == 1


def test_refresh_without_index(tmp_path):
    """Refreshing a nonexistent index should raise an error."""

    with pytest.raises(FileNotFoundError):

        refresh_index(
            tmp_path,
            CountingProvider()
        )


def test_multiple_consecutive_refreshes(indexed_repo):
    """Repeated refreshes must not duplicate records."""

    root, provider = indexed_repo

    first = refresh_index(
        root,
        provider
    )

    second = refresh_index(
        root,
        provider
    )

    third = refresh_index(
        root,
        provider
    )

    assert first.generated_embeddings == 0

    assert second.generated_embeddings == 0

    assert third.generated_embeddings == 0

    assert first.status == second.status

    assert second.status == third.status


def test_empty_file_removes_previous_chunks(indexed_repo):
    """An empty source file should not retain previous chunks."""

    root, provider = indexed_repo

    (root / "auth.py").write_text(
        "",
        encoding="utf-8"
    )

    result = refresh_index(
        root,
        provider
    )

    assert result.modified_files == 1

    assert result.generated_embeddings == 0

    assert result.status.files == 2

    assert result.status.chunks == 1

    assert result.status.embeddings == 1


def test_new_symbol_is_searchable_after_refresh(indexed_repo):
    """New source should become searchable without a full rebuild."""

    root, provider = indexed_repo

    (root / "auth.py").write_text(
        "def validate_session():\n"
        "    return True\n",
        encoding="utf-8"
    )

    refresh_index(
        root,
        provider
    )

    response = search_repository(
        root=root,
        query="validate_session",
        provider=provider,
        mode="hybrid",
        top_k=1
    )

    assert response.results

    assert (
        response.results[0].symbol
        == "validate_session"
    )


def test_deleted_symbol_is_no_longer_searchable(indexed_repo):
    """Removed source must not appear in keyword results."""

    root, provider = indexed_repo

    (root / "auth.py").unlink()

    refresh_index(
        root,
        provider
    )

    response = search_repository(
        root=root,
        query="login",
        mode="keyword"
    )

    assert all(
        result.file_path != "auth.py"
        for result in response.results
    )


def test_database_integrity_after_refresh(indexed_repo):
    """Incremental updates must preserve SQLite integrity."""

    root, provider = indexed_repo

    (root / "auth.py").write_text(
        "def validate_token():\n"
        "    return True\n",
        encoding="utf-8"
    )

    (root / "payment.py").unlink()

    (root / "dashboard.py").write_text(
        "def render_dashboard():\n"
        "    return True\n",
        encoding="utf-8"
    )

    refresh_index(
        root,
        provider
    )

    with closing(
        connect_database(
            root,
            read_only=True
        )
    ) as connection:

        integrity = connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        foreign_key_violations = connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        chunks = connection.execute(
            "SELECT COUNT(*) FROM chunks"
        ).fetchone()[0]

        embeddings = connection.execute(
            "SELECT COUNT(*) FROM embeddings"
        ).fetchone()[0]

        fts_entries = connection.execute(
            "SELECT COUNT(*) FROM chunks_fts"
        ).fetchone()[0]

    assert integrity == "ok"

    assert foreign_key_violations == []

    assert chunks == embeddings == fts_entries


def test_unchanged_embedding_bytes_preserved(indexed_repo):
    """Existing vectors must remain identical when files are unchanged."""

    root, provider = indexed_repo

    with closing(
        connect_database(
            root,
            read_only=True
        )
    ) as connection:

        before = {
            row["chunk_id"]: row["vector"]

            for row in connection.execute(
                "SELECT chunk_id, vector FROM embeddings"
            )
        }

    refresh_index(
        root,
        provider
    )

    with closing(
        connect_database(
            root,
            read_only=True
        )
    ) as connection:

        after = {
            row["chunk_id"]: row["vector"]

            for row in connection.execute(
                "SELECT chunk_id, vector FROM embeddings"
            )
        }

    assert before == after


def test_full_rebuild_regenerates_embeddings(indexed_repo):
    """An explicit full rebuild should regenerate all vectors."""

    root, provider = indexed_repo

    before = provider.document_calls

    result = build_index(
        root,
        provider,
        rebuild=True
    )

    assert (
        provider.document_calls
        == before + result.embeddings
    )


def test_cli_incremental_imports():
    """Regression test for the previously encountered import errors."""

    from repomind.storage import (
        get_file_hashes,
        delete_indexed_file
    )

    from repomind.indexing import (
        refresh_index,
        IncrementalResult
    )

    from repomind.commands.index import (
        refresh_index as cli_refresh_index
    )

    assert callable(get_file_hashes)

    assert callable(delete_indexed_file)

    assert callable(refresh_index)

    assert cli_refresh_index is refresh_index

    assert IncrementalResult is not None