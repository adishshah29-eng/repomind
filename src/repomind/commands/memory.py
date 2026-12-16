import json

from pathlib import Path

import typer

from repomind.memory import (
    save_memory,
    search_memory,
    delete_memory,
)


def execute_memory(action, **kwargs):

    try:

        result = action(**kwargs)

        typer.echo(
            json.dumps(
                result,
                indent=2,
                ensure_ascii=False,
            )
        )

    except Exception as error:

        typer.echo(
            f"Memory operation failed: {error}",
            err=True,
        )

        raise typer.Exit(1) from error


def remember(

    title: str = typer.Argument(...),

    content: str = typer.Argument(...),

    kind: str = typer.Option(
        "note",
        "--kind",
    ),

    path: Path = typer.Option(
        Path("."),
        "--path",
        exists=True,
        file_okay=False,
        resolve_path=True,
    ),
):
    """Save persistent project memory."""

    execute_memory(
        save_memory,
        root=path,
        title=title,
        content=content,
        kind=kind,
    )


def memories(

    query: str = typer.Option(
        "",
        "--query",
        "-q",
    ),

    kind: str | None = typer.Option(
        None,
        "--kind",
    ),

    limit: int = typer.Option(
        10,
        "--limit",
        min=1,
        max=20,
    ),

    path: Path = typer.Option(
        Path("."),
        "--path",
        exists=True,
        file_okay=False,
        resolve_path=True,
    ),
):
    """Search or list saved project memories."""

    execute_memory(
        search_memory,
        root=path,
        query=query,
        kind=kind,
        limit=limit,
    )


def forget(

    memory_id: int = typer.Argument(...),

    path: Path = typer.Option(
        Path("."),
        "--path",
        exists=True,
        file_okay=False,
        resolve_path=True,
    ),
):
    """Delete a saved project memory by ID."""

    execute_memory(
        delete_memory,
        root=path,
        memory_id=memory_id,
    )