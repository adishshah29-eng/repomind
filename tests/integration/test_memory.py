from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pytest

from repomind.embeddings import EmbeddingProvider
from repomind.indexing import build_index

from repomind.memory import (
    save_memory,
    search_memory,
    delete_memory,
    get_memory_path,
)


class FakeProvider(EmbeddingProvider):

    model_name = "memory-test-model"
    dimension = 3

    def embed_documents(self, documents):

        for _ in documents:
            yield np.array([1, 0, 0], dtype=np.float32)

    def embed_query(self, query):

        return np.array([1, 0, 0], dtype=np.float32)


def test_save_memory(tmp_path):

    result = save_memory(
        tmp_path,
        title="Database architecture",
        content="Use SQLite and FTS5.",
        kind="decision",
    )

    assert result["id"] == 1
    assert result["kind"] == "decision"
    assert get_memory_path(tmp_path).is_file()


def test_memory_persistence(tmp_path):

    save_memory(
        tmp_path,
        title="Embedding model",
        content="Use BGE Small.",
    )

    results = search_memory(tmp_path)

    assert len(results) == 1
    assert results[0]["title"] == "Embedding model"


def test_search_by_title(tmp_path):

    save_memory(
        tmp_path,
        title="Database architecture",
        content="Use local storage.",
    )

    results = search_memory(
        tmp_path,
        query="database",
    )

    assert len(results) == 1


def test_search_by_content(tmp_path):

    save_memory(
        tmp_path,
        title="Storage",
        content="Use SQLite and FTS5.",
    )

    results = search_memory(
        tmp_path,
        query="fts5",
    )

    assert len(results) == 1


def test_case_insensitive_search(tmp_path):

    save_memory(
        tmp_path,
        title="SQLite",
        content="Local database.",
    )

    results = search_memory(
        tmp_path,
        query="SQLITE",
    )

    assert len(results) == 1


def test_multiple_search_terms(tmp_path):

    save_memory(
        tmp_path,
        title="Database",
        content="SQLite with FTS5.",
    )

    save_memory(
        tmp_path,
        title="Frontend",
        content="React dashboard.",
    )

    results = search_memory(
        tmp_path,
        query="database fts5",
    )

    assert len(results) == 1

    assert results[0]["title"] == "Database"


def test_filter_by_kind(tmp_path):

    save_memory(
        tmp_path,
        title="Architecture",
        content="Use modular design.",
        kind="decision",
    )

    save_memory(
        tmp_path,
        title="Next task",
        content="Build dashboard.",
        kind="handoff",
    )

    results = search_memory(
        tmp_path,
        kind="handoff",
    )

    assert len(results) == 1

    assert results[0]["title"] == "Next task"


def test_delete_memory(tmp_path):

    memory = save_memory(
        tmp_path,
        title="Temporary",
        content="Delete this memory.",
    )

    assert delete_memory(
        tmp_path,
        memory["id"],
    )

    assert search_memory(tmp_path) == []


def test_delete_missing_memory(tmp_path):

    assert delete_memory(
        tmp_path,
        999,
    ) is False


def test_empty_database(tmp_path):

    assert search_memory(tmp_path) == []

    assert not get_memory_path(tmp_path).exists()


def test_memory_limit(tmp_path):

    for number in range(5):

        save_memory(
            tmp_path,
            title=f"Memory {number}",
            content="Test content.",
        )

    results = search_memory(
        tmp_path,
        limit=2,
    )

    assert len(results) == 2


def test_latest_memories_first(tmp_path):

    save_memory(
        tmp_path,
        title="First",
        content="First memory.",
    )

    save_memory(
        tmp_path,
        title="Second",
        content="Second memory.",
    )

    results = search_memory(tmp_path)

    assert results[0]["title"] == "Second"


def test_invalid_memory_kind(tmp_path):

    with pytest.raises(ValueError):

        save_memory(
            tmp_path,
            title="Test",
            content="Test memory.",
            kind="invalid",
        )


@pytest.mark.parametrize(
    "title, content",
    [
        ("", "Valid content"),
        ("Valid title", ""),
        ("a" * 201, "Valid content"),
        ("Valid title", "a" * 4001),
    ],
)
def test_invalid_memory_content(
    tmp_path,
    title,
    content,
):

    with pytest.raises(ValueError):

        save_memory(
            tmp_path,
            title=title,
            content=content,
        )


def test_repository_memory_isolation(tmp_path):

    first = tmp_path / "first"
    second = tmp_path / "second"

    first.mkdir()
    second.mkdir()

    save_memory(
        first,
        title="Private project context",
        content="First repository only.",
    )

    assert len(search_memory(first)) == 1

    assert search_memory(second) == []


def test_sql_injection_is_treated_as_data(tmp_path):

    save_memory(
        tmp_path,
        title="Safe memory",
        content="Architecture decision.",
    )

    results = search_memory(
        tmp_path,
        query="' OR 1=1 --",
    )

    assert results == []

    assert len(search_memory(tmp_path)) == 1


def test_memory_cli_imports():

    from repomind.commands.memory import (
        remember,
        memories,
        forget,
    )

    assert callable(remember)
    assert callable(memories)
    assert callable(forget)


def test_database_without_schema(tmp_path):

    path = get_memory_path(tmp_path)
    path.parent.mkdir()
    path.touch()

    assert search_memory(tmp_path) == []
    assert delete_memory(tmp_path, 1) is False


def test_memory_directory_is_ignored_by_git(tmp_path):

    save_memory(tmp_path, title="Private", content="Local only.")

    ignore_file = get_memory_path(tmp_path).parent / ".gitignore"

    assert ignore_file.read_text(encoding="utf-8") == "*\n"


def test_concurrent_saves(tmp_path):

    with ThreadPoolExecutor(max_workers=8) as pool:

        saved = list(
            pool.map(
                lambda number: save_memory(
                    tmp_path,
                    title=f"Memory {number}",
                    content="Concurrent write.",
                ),
                range(16),
            )
        )

    assert len({memory["id"] for memory in saved}) == 16


def test_memory_survives_index_rebuild(tmp_path):

    (tmp_path / "app.py").write_text(
        "def helper():\n    return 1\n",
        encoding="utf-8",
    )

    save_memory(tmp_path, title="Keep", content="Across rebuilds.")

    build_index(tmp_path, FakeProvider())
    build_index(tmp_path, FakeProvider(), rebuild=True)

    assert search_memory(tmp_path)[0]["title"] == "Keep"
