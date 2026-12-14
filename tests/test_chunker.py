from repomind.chunker import chunk_file
from repomind.parser import extract_symbols


def test_python_function():

    source = (
        "def login(username):\n"
        "    return username\n"
    )

    chunks = chunk_file(
        "auth.py",
        "Python",
        source
    )

    assert len(chunks) == 1
    assert chunks[0].symbol == "login"
    assert chunks[0].kind == "function"
    assert chunks[0].start_line == 1
    assert chunks[0].end_line == 2


def test_multiple_python_functions():

    source = (
        "def login():\n"
        "    pass\n\n"
        "def logout():\n"
        "    pass\n"
    )

    chunks = chunk_file(
        "auth.py",
        "Python",
        source
    )

    names = {
        chunk.symbol
        for chunk in chunks
    }

    assert "login" in names
    assert "logout" in names


def test_python_class_methods():

    source = (
        "class AuthService:\n"
        "    def login(self):\n"
        "        pass\n\n"
        "    def logout(self):\n"
        "        pass\n"
    )

    chunks = chunk_file(
        "auth.py",
        "Python",
        source
    )

    names = {
        chunk.symbol
        for chunk in chunks
    }

    assert "AuthService" in names
    assert "AuthService.login" in names
    assert "AuthService.logout" in names


def test_decorated_python_function():

    source = (
        "@staticmethod\n"
        "def login():\n"
        "    pass\n"
    )

    symbols = extract_symbols(
        "auth.py",
        source
    )

    assert symbols[0].name == "login"
    assert symbols[0].start_line == 1


def test_javascript_function():

    source = (
        "function login(user) {\n"
        "    return authenticate(user);\n"
        "}\n"
    )

    chunks = chunk_file(
        "auth.js",
        "JavaScript",
        source
    )

    assert chunks[0].symbol == "login"
    assert chunks[0].kind == "function"
    assert chunks[0].end_line == 3


def test_typescript_arrow_function():

    source = (
        "export const login = (user: string) => {\n"
        "    return user;\n"
        "};\n"
    )

    chunks = chunk_file(
        "auth.ts",
        "TypeScript",
        source
    )

    assert chunks[0].symbol == "login"


def test_tsx_component():

    source = (
        "export const Login = () => {\n"
        "    return <button>Login</button>;\n"
        "};\n"
    )

    chunks = chunk_file(
        "Login.tsx",
        "TypeScript",
        source
    )

    assert chunks[0].symbol == "Login"


def test_markdown_fallback():

    chunks = chunk_file(
        "README.md",
        "Markdown",
        "# RepoMind\n\nLocal AI retrieval."
    )

    assert len(chunks) >= 1
    assert chunks[0].kind == "context"


def test_empty_content():

    chunks = chunk_file(
        "empty.py",
        "Python",
        ""
    )

    assert chunks == []


def test_large_content_is_split():

    source = "\n".join(
        "Some documentation text."
        for _ in range(200)
    )

    chunks = chunk_file(
        "README.md",
        "Markdown",
        source
    )

    assert len(chunks) > 1

    assert all(
        chunk.end_line - chunk.start_line + 1 <= 60
        for chunk in chunks
    )


def test_deterministic_chunk_id():

    source = "def login():\n    pass"

    first = chunk_file(
        "auth.py",
        "Python",
        source
    )

    second = chunk_file(
        "auth.py",
        "Python",
        source
    )

    assert first[0].id == second[0].id


def test_source_lines_are_correct():

    source = (
        "import os\n\n"
        "def login():\n"
        "    return True\n"
    )

    chunks = chunk_file(
        "auth.py",
        "Python",
        source
    )

    lines = source.splitlines()

    for chunk in chunks:

        expected = "\n".join(
            lines[
                chunk.start_line - 1:
                chunk.end_line
            ]
        )

        assert chunk.content == expected


def test_invalid_code_fallback():

    chunks = chunk_file(
        "broken.py",
        "Python",
        "def login(\n"
    )

    assert len(chunks) >= 1
    assert chunks[0].kind == "context"


def test_windows_line_endings():

    source = (
        "def login():\r\n"
        "    return True\r\n"
    )

    chunks = chunk_file(
        "auth.py",
        "Python",
        source
    )

    assert chunks[0].start_line == 1
    assert chunks[0].end_line == 2
    assert "\r" not in chunks[0].content