from pathlib import Path

import typer


def serve(
    path: Path = typer.Option(
        Path("."),
        "--path",
        exists=True,
        file_okay=False,
        resolve_path=True,
        help="Repository directory.",
    ),
):
    """Start the RepoMind MCP server."""

    try:

        from repomind.mcp_server import run_server

        from repomind.indexing import read_index_status

        read_index_status(path)

        run_server(path)

    except ImportError as error:

        typer.echo(
            f"MCP dependency or import error: {error}",
            err=True,
        )

        raise typer.Exit(code=1) from error

    except Exception as error:

        typer.echo(
            f"MCP server failed: {error}",
            err=True,
        )

        raise typer.Exit(code=1) from error