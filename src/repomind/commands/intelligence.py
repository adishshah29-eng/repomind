import json

from pathlib import Path

import typer

from rich.table import Table

from repomind.intelligence import (
    repository_tree,
    dependency_report,
)

from repomind.utils.console import console


def tree(

    path: Path = typer.Option(
        Path("."),
        "--path",
        exists=True,
        file_okay=False,
        resolve_path=True,
    ),

    limit: int = typer.Option(
        200,
        "--limit",
        min=1,
        max=1000,
    ),

    json_output: bool = typer.Option(
        False,
        "--json",
    ),
):

    """Display the repository structure."""

    try:

        result = repository_tree(
            root=path,
            limit=limit,
        )

        if json_output:

            typer.echo(
                json.dumps(
                    result,
                    indent=2,
                    ensure_ascii=False,
                )
            )

            return

        console.print(
            result["tree"],
            markup=False,
        )

        console.print(
            f"\nFiles: "
            f"{result['returned_files']}/"
            f"{result['total_files']}"
        )

    except Exception as error:

        typer.echo(
            f"Tree failed: {error}",
            err=True,
        )

        raise typer.Exit(1) from error


def deps(

    file_path: str = typer.Argument(...),

    path: Path = typer.Option(
        Path("."),
        "--path",
        exists=True,
        file_okay=False,
        resolve_path=True,
    ),

    direction: str = typer.Option(
        "outgoing",
        "--direction",
    ),

    depth: int = typer.Option(
        1,
        "--depth",
        min=1,
        max=10,
    ),

    limit: int = typer.Option(
        100,
        "--limit",
        min=1,
        max=500,
    ),

    json_output: bool = typer.Option(
        False,
        "--json",
    ),
):

    """Inspect internal file dependencies."""

    try:

        result = dependency_report(

            root=path,

            file_path=file_path,

            direction=direction,

            depth=depth,

            limit=limit,
        )

        if json_output:

            typer.echo(
                json.dumps(
                    result,
                    indent=2,
                    ensure_ascii=False,
                )
            )

            return

        table = Table(
            title="RepoMind Dependencies"
        )

        table.add_column(
            "File",
            overflow="fold",
        )

        table.add_column("Distance")

        for item in result["results"]:

            table.add_row(
                item["file_path"],
                str(item["distance"]),
            )

        console.print(table)

        console.print(
            f"\nDependencies: {result['count']}"
        )

        console.print(
            f"Graph nodes: {result['graph_nodes']}"
        )

        console.print(
            f"Graph edges: {result['graph_edges']}"
        )

        if result["truncated"]:

            console.print(
                "Additional results omitted."
            )

    except Exception as error:

        typer.echo(
            f"Dependency lookup failed: {error}",
            err=True,
        )

        raise typer.Exit(1) from error