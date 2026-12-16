import asyncio
import json
import sys

import numpy as np
import pytest

from mcp import ClientSession, StdioServerParameters

from mcp.client.stdio import stdio_client

from repomind.embeddings import EmbeddingProvider

from repomind.indexing import build_index


class FakeMCPProvider(EmbeddingProvider):

    @property
    def model_name(self):
        return "mcp-test-model"

    @property
    def dimension(self):
        return 3

    def embed_documents(self, documents):

        for document in documents:

            yield np.array(
                [1, 0, 0],
                dtype=np.float32,
            )

    def embed_query(self, query):

        return np.array(
            [1, 0, 0],
            dtype=np.float32,
        )


@pytest.fixture
def indexed_repo(tmp_path):

    (tmp_path / "auth.py").write_text(
        "def authenticate_user():\n"
        "    return True\n",
        encoding="utf-8",
    )

    (tmp_path / "payment.py").write_text(
        "def process_payment():\n"
        "    return True\n",
        encoding="utf-8",
    )

    (tmp_path / ".env").write_text(
        "API_KEY=fake-test-secret",
        encoding="utf-8",
    )

    build_index(
        tmp_path,
        FakeMCPProvider(),
    )

    return tmp_path


def read_result(result):

    assert not result.isError

    structured = getattr(
        result,
        "structuredContent",
        None,
    )

    if structured is not None:
        return structured

    return json.loads(
        result.content[0].text
    )


async def call_tool(root, name, arguments=None):

    parameters = StdioServerParameters(
        command=sys.executable,
        args=[
            "-m",
            "repomind.cli",
            "serve",
            "--path",
            str(root),
        ],
    )

    async with stdio_client(
        parameters
    ) as (reader, writer):

        async with ClientSession(
            reader,
            writer,
        ) as session:

            await session.initialize()

            return await session.call_tool(
                name,
                arguments or {},
            )


def test_mcp_tool_registration(indexed_repo):

    async def execute():

        parameters = StdioServerParameters(
            command=sys.executable,
            args=[
                "-m",
                "repomind.cli",
                "serve",
                "--path",
                str(indexed_repo),
            ],
        )

        async with stdio_client(
            parameters
        ) as (reader, writer):

            async with ClientSession(
                reader,
                writer,
            ) as session:

                await session.initialize()

                response = await session.list_tools()

                return {
                    tool.name
                    for tool in response.tools
                }

    tools = asyncio.run(execute())

    assert tools == {
        "search_code",
        "find_symbol",
        "get_file_context",
        "refresh_index",
        "get_index_status",
        "list_indexed_files",
        "get_repository_tree",
        "get_dependencies",
        "analyze_impact",
        "save_memory",
        "search_memory",
        "delete_memory",
    }


def test_mcp_index_status(indexed_repo):

    response = asyncio.run(
        call_tool(
            indexed_repo,
            "get_index_status",
        )
    )

    result = read_result(response)

    assert result["files"] == 2

    assert result["embeddings"] == 2


def test_mcp_keyword_search(indexed_repo):

    response = asyncio.run(
        call_tool(
            indexed_repo,
            "search_code",
            {
                "query": "authenticate_user",
                "mode": "keyword",
                "top_k": 1,
            },
        )
    )

    result = read_result(response)

    assert result["results"][0]["symbol"] == (
        "authenticate_user"
    )

    assert result["vectors_searched"] == 0


def test_mcp_find_symbol(indexed_repo):

    response = asyncio.run(
        call_tool(
            indexed_repo,
            "find_symbol",
            {
                "symbol": "authenticate_user",
            },
        )
    )

    result = read_result(response)

    assert result["count"] == 1

    assert result["results"][0]["file_path"] == (
        "auth.py"
    )


def test_mcp_get_file_context(indexed_repo):

    response = asyncio.run(
        call_tool(
            indexed_repo,
            "get_file_context",
            {
                "file_path": "auth.py",
                "start_line": 1,
                "end_line": 2,
            },
        )
    )

    result = read_result(response)

    assert "authenticate_user" in result["content"]

    assert result["start_line"] == 1

    assert result["end_line"] == 2


def test_mcp_list_indexed_files(indexed_repo):

    response = asyncio.run(
        call_tool(
            indexed_repo,
            "list_indexed_files",
        )
    )

    result = read_result(response)

    paths = {
        file["path"]
        for file in result["files"]
    }

    assert paths == {
        "auth.py",
        "payment.py",
    }


@pytest.mark.parametrize(
    "file_path",
    [
        ".env",
        "../outside.py",
        "nonexistent.py",
    ],
)
def test_mcp_rejects_invalid_paths(
    indexed_repo,
    file_path,
):

    response = asyncio.run(
        call_tool(
            indexed_repo,
            "get_file_context",
            {
                "file_path": file_path,
            },
        )
    )

    assert response.isError


def test_mcp_rejects_invalid_top_k(indexed_repo):

    response = asyncio.run(
        call_tool(
            indexed_repo,
            "search_code",
            {
                "query": "authentication",
                "mode": "keyword",
                "top_k": 1000,
            },
        )
    )

    assert response.isError


def mcp_result(root, name, arguments=None):

    return read_result(
        asyncio.run(
            call_tool(root, name, arguments)
        )
    )


def test_mcp_memory_persists_across_sessions(indexed_repo):

    saved = mcp_result(
        indexed_repo,
        "save_memory",
        {"title": "Handoff", "content": "Continue with payments."},
    )

    found = mcp_result(
        indexed_repo,
        "search_memory",
        {"query": "PAYMENTS"},
    )

    assert found["results"][0]["id"] == saved["id"]

    deleted = mcp_result(
        indexed_repo,
        "delete_memory",
        {"memory_id": saved["id"]},
    )

    assert deleted["deleted"] is True


@pytest.mark.parametrize(
    "name, arguments, expected",
    [
        ("get_repository_tree", {}, "payment.py"),
        ("get_dependencies", {"file_path": "checkout.py"}, "payment.py"),
        ("analyze_impact", {"file_path": "payment.py"}, "checkout.py"),
    ],
)
def test_mcp_intelligence_tools(
    indexed_repo,
    name,
    arguments,
    expected,
):

    (indexed_repo / "checkout.py").write_text(
        "import payment\n",
        encoding="utf-8",
    )

    result = mcp_result(indexed_repo, name, arguments)

    assert expected in json.dumps(result)
