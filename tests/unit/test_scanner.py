import os
import subprocess
import sys
from repomind.scanner import scan_repository


def test_detects_python_file(tmp_path):

    file = tmp_path / "main.py"

    file.write_text(
        "print('Hello RepoMind')",
        encoding="utf-8"
    )

    results = scan_repository(tmp_path)

    assert len(results) == 1
    assert results[0].path == "main.py"
    assert results[0].language == "Python"


def test_ignores_sensitive_files(tmp_path):

    (tmp_path / ".env").write_text(
        "API_KEY=test-secret"
    )

    (tmp_path / "main.py").write_text(
        "print('hello')"
    )

    results = scan_repository(tmp_path)

    paths = [file.path for file in results]

    assert ".env" not in paths
    assert "main.py" in paths


def test_ignores_node_modules(tmp_path):

    dependencies = tmp_path / "node_modules"

    dependencies.mkdir()

    (dependencies / "library.js").write_text(
        "console.log('dependency')"
    )

    (tmp_path / "app.js").write_text(
        "console.log('application')"
    )

    results = scan_repository(tmp_path)

    paths = [file.path for file in results]

    assert paths == ["app.js"]


def test_respects_gitignore(tmp_path):

    (tmp_path / ".gitignore").write_text(
        "ignored.py\n"
    )

    (tmp_path / "ignored.py").write_text(
        "print('ignore me')"
    )

    (tmp_path / "main.py").write_text(
        "print('keep me')"
    )

    results = scan_repository(tmp_path)

    paths = [file.path for file in results]

    assert paths == ["main.py"]


def test_respects_repomindignore(tmp_path):

    (tmp_path / ".repomindignore").write_text(
        "private.md\n"
    )

    (tmp_path / "private.md").write_text(
        "Private documentation"
    )

    (tmp_path / "README.md").write_text(
        "Public documentation"
    )

    results = scan_repository(tmp_path)

    paths = [file.path for file in results]

    assert paths == ["README.md"]


def test_nested_gitignore(tmp_path):

    folder = tmp_path / "src"

    folder.mkdir()

    (folder / ".gitignore").write_text(
        "ignored.py\n"
    )

    (folder / "ignored.py").write_text(
        "print('ignored')"
    )

    (folder / "app.py").write_text(
        "print('included')"
    )

    results = scan_repository(tmp_path)

    paths = [file.path for file in results]

    assert paths == ["src/app.py"]


def test_ignores_large_files(tmp_path):

    (tmp_path / "large.py").write_text(
        "x" * (1024 * 1024 + 1)
    )

    results = scan_repository(tmp_path)

    assert results == []

def test_redirected_output_survives_unencodable_characters():

    code = (
        "from repomind.utils.console import console;"
        "console.print(chr(0x280b))"
    )

    result = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        env={**os.environ, "PYTHONIOENCODING": "cp1252"},
    )

    assert result.returncode == 0, result.stderr
