"""Ignored, sensitive and stale content must not reach any output."""

import asyncio
import json

import numpy as np
import pytest

from repomind.embeddings import EmbeddingProvider
from repomind.indexing import build_index
from repomind.intelligence import dependency_report, repository_tree
from repomind.intelligence.projection import collect_points
from repomind.mcp_server import server as mcp_server
from repomind.retrieval import search_repository


class FakeProvider(EmbeddingProvider):

    model_name = "leak-test-model"
    dimension = 3

    def embed_documents(self, documents):
        for _ in documents:
            yield np.array([1, 0, 0], dtype=np.float32)

    def embed_query(self, query):
        return np.array([1, 0, 0], dtype=np.float32)


HIDDEN = ["secrets.yaml", "private/notes.py", "later.py", "edited.py"]


@pytest.fixture
def repo(tmp_path):

    def write(name, text):
        path = tmp_path / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(text, encoding="utf-8")

    write("app.py", "def handler():\n    return 1\n")
    write(".gitignore", "private/\n")
    write(".env", "LEAKMARK=handler\n")
    write("secrets.yaml", "handler: LEAKMARK\n")
    write("private/notes.py", "def handler():\n    return 'LEAKMARK'\n")
    write("later.py", "def handler():\n    return 'LEAKMARK'\n")
    write("edited.py", "def handler():\n    return 'LEAKMARK'\n")

    build_index(tmp_path, FakeProvider())

    # One file is ignored after indexing, another changes on disk.
    write(".gitignore", "private/\nlater.py\n")
    write("edited.py", "x = 1\n")

    return tmp_path


def assert_clean(output):

    text = json.dumps(output, default=str)

    assert "LEAKMARK" not in text

    for name in (".env", "secrets.yaml", "private/notes.py", "later.py"):
        assert f'"{name}"' not in text


@pytest.mark.parametrize("mode", ["semantic", "keyword", "hybrid"])
def test_search_never_returns_hidden_content(repo, mode):

    response = search_repository(
        repo, "handler LEAKMARK", FakeProvider(), top_k=20, mode=mode
    )

    assert {r.file_path for r in response.results} <= {"app.py"}
    assert_clean([r.content for r in response.results])


def test_mcp_tools_never_return_hidden_content(repo):

    server = mcp_server.create_server(repo)

    def call(name, arguments):
        return str(asyncio.run(server.call_tool(name, arguments)))

    for output in (
        call("find_symbol", {"symbol": "handler", "source_only": False}),
        call("list_indexed_files", {}),
        call("get_repository_tree", {}),
    ):
        assert "LEAKMARK" not in output
        assert "later.py" not in output
        assert "notes.py" not in output

    for name in (".env", "secrets.yaml", "private/notes.py", "later.py"):
        with pytest.raises(Exception):
            call("get_file_context", {"file_path": name})


def test_intelligence_outputs_skip_hidden_files(repo):

    assert_clean(repository_tree(root=repo, limit=200))
    assert_clean(collect_points(repo))

    with pytest.raises(ValueError):
        dependency_report(repo, "later.py")

    assert {p["file"] for p in collect_points(repo)["points"]} == {"app.py"}
