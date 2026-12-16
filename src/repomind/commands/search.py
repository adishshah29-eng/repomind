from pathlib import Path
from dataclasses import asdict
import json

import typer

from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.syntax import Syntax

from repomind.embeddings import (
    create_embedding_provider
)

from repomind.retrieval import semantic_search

from repomind.utils.console import console


LEXERS = {
    "Python": "python",
    "JavaScript": "javascript",
    "TypeScript": "typescript",
    "Markdown": "markdown",
    "JSON": "json",
    "HTML": "html",
    "CSS": "css",
    "SQL": "sql",
    "YAML": "yaml",
    "TOML": "toml",
    "PowerShell": "powershell",
    "Shell": "bash",
}


def search(
    query: str = typer.Argument(
        ...,
        help="Natural language query to search."
    ),

    path: Path = typer.Option(
        Path("."),
        "--path",
        exists=True,
        file_okay=False,
        resolve_path=True,
        help="Indexed repository directory."
    ),

    top_k: int = typer.Option(
        5,
        "--top-k",
        "-k",
        min=1,
        max=100,
        help="Maximum number of results."
    ),

    show_content: bool = typer.Option(
        False,
        "--show-content",
        help="Display retrieved source code."
    ),

    json_output: bool = typer.Option(
        False,
        "--json",
        help="Return machine-readable JSON."
    )
):
    """Search indexed repository code using semantic retrieval."""

    try:

        provider = create_embedding_provider(
            offline=True
        )

        if json_output:

            response = semantic_search(
                root=path,
                query=query,
                provider=provider,
                top_k=top_k
            )

        else:

            with console.status(
                "Searching repository..."
            ):

                response = semantic_search(
                    root=path,
                    query=query,
                    provider=provider,
                    top_k=top_k
                )

    except Exception as error:

        typer.echo(
            f"Search failed: {error}",
            err=True
        )

        raise typer.Exit(code=1) from error

    if json_output:

        typer.echo(
            json.dumps(
                asdict(response),
                indent=2,
                ensure_ascii=False,
                allow_nan=False
            )
        )

        return

    table = Table(
        title="RepoMind Semantic Search"
    )

    table.add_column("Rank")
    table.add_column("File", overflow="fold")
    table.add_column("Symbol", overflow="fold")
    table.add_column("Lines")
    table.add_column("Similarity")

    for rank, result in enumerate(
        response.results,
        start=1
    ):

        table.add_row(
            str(rank),
            Text(result.file_path),
            Text(result.symbol or "—"),
            f"{result.start_line}-{result.end_line}",
            f"{result.score:.4f}"
        )

    console.print(table)

    if show_content:

        for rank, result in enumerate(
            response.results,
            start=1
        ):

            console.rule(
                Text(
                    f"Result {rank}: "
                    f"{result.file_path}:"
                    f"{result.start_line}-"
                    f"{result.end_line}"
                )
            )

            syntax = Syntax(
                result.content,
                LEXERS.get(
                    result.language,
                    "text"
                ),
                line_numbers=True,
                start_line=result.start_line,
                word_wrap=True
            )

            console.print(syntax)

    if not response.results:

        console.print(
            "[yellow]No current source results found.[/yellow]"
        )

    console.print(
        Panel(
            Text(
                f"Query: {response.query}\n"
                f"Model: {response.model_name}\n"
                f"Vectors searched: "
                f"{response.vectors_searched}\n"
                f"Results returned: "
                f"{len(response.results)}\n"
                f"Stale candidate files skipped: "
                f"{response.stale_files_skipped}\n"
                f"Search duration: "
                f"{response.duration_ms:.2f} ms"
            ),
            title="Search Summary",
            border_style="green"
        )
    )

    if response.stale_files_skipped:

        console.print(
            "[yellow]Some indexed files have changed "
            "or are no longer eligible. "
            "Run 'repomind index' to refresh.[/yellow]"
        )