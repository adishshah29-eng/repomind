import pytest

from repomind.intelligence import (
    build_dependency_graph,
    dependency_report,
    repository_tree,
)


@pytest.fixture
def repository(tmp_path):

    package = tmp_path / "src" / "example"

    package.mkdir(
        parents=True
    )

    (package / "__init__.py").write_text(
        "",
        encoding="utf-8",
    )

    (package / "auth.py").write_text(
        "def login():\n"
        "    return True\n",
        encoding="utf-8",
    )

    (package / "service.py").write_text(
        "from .auth import login\n",
        encoding="utf-8",
    )

    (package / "api.py").write_text(
        "from example.service import login\n",
        encoding="utf-8",
    )

    (tmp_path / ".env").write_text(
        "API_KEY=fake-test-secret",
        encoding="utf-8",
    )

    return tmp_path


def test_dependency_graph(repository):

    graph = build_dependency_graph(
        repository
    )

    edges = {
        (edge.source, edge.target)
        for edge in graph.edges
    }

    assert (
        "src/example/service.py",
        "src/example/auth.py",
    ) in edges

    assert (
        "src/example/api.py",
        "src/example/service.py",
    ) in edges


def test_outgoing_dependencies(repository):

    result = dependency_report(

        root=repository,

        file_path="src/example/service.py",

        direction="outgoing",
    )

    assert result["count"] == 1

    assert (
        result["results"][0]["file_path"]
        == "src/example/auth.py"
    )


def test_reverse_dependencies(repository):

    result = dependency_report(

        root=repository,

        file_path="src/example/auth.py",

        direction="incoming",
    )

    assert result["count"] == 1

    assert (
        result["results"][0]["file_path"]
        == "src/example/service.py"
    )


def test_transitive_dependencies(repository):

    result = dependency_report(

        root=repository,

        file_path="src/example/auth.py",

        direction="incoming",

        depth=3,
    )

    paths = {
        item["file_path"]: item["distance"]
        for item in result["results"]
    }

    assert paths[
        "src/example/service.py"
    ] == 1

    assert paths[
        "src/example/api.py"
    ] == 2


def test_external_dependencies_are_excluded(repository):

    file = (
        repository
        / "src"
        / "example"
        / "external.py"
    )

    file.write_text(
        "import os\n"
        "import numpy\n",
        encoding="utf-8",
    )

    result = dependency_report(

        root=repository,

        file_path="src/example/external.py",
    )

    assert result["count"] == 0


def test_repository_tree(repository):

    result = repository_tree(repository)

    assert "auth.py" in result["tree"]

    assert "service.py" in result["tree"]

    assert ".env" not in result["tree"]


def test_invalid_file(repository):

    with pytest.raises(ValueError):

        dependency_report(

            root=repository,

            file_path="missing.py",
        )


def test_invalid_direction(repository):

    with pytest.raises(ValueError):

        dependency_report(

            root=repository,

            file_path="src/example/auth.py",

            direction="invalid",
        )


def test_circular_dependencies(repository):

    package = (
        repository
        / "src"
        / "example"
    )

    (package / "first.py").write_text(
        "from . import second\n",
        encoding="utf-8",
    )

    (package / "second.py").write_text(
        "from . import first\n",
        encoding="utf-8",
    )

    result = dependency_report(

        root=repository,

        file_path="src/example/first.py",

        direction="outgoing",

        depth=10,
    )

    assert result["count"] == 1

    assert (
        result["results"][0]["file_path"]
        == "src/example/second.py"
    )


def test_invalid_python_is_skipped(repository):

    file = (
        repository
        / "src"
        / "example"
        / "broken.py"
    )

    file.write_text(
        "def broken(:",
        encoding="utf-8",
    )

    graph = build_dependency_graph(
        repository
    )

    assert (
        "src/example/broken.py"
        in graph.skipped_files
    )


def test_tree_limit(repository):

    result = repository_tree(
        repository,
        limit=1,
    )

    assert result["returned_files"] == 1

    assert result["truncated"] is True