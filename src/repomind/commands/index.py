from pathlib import Path
import time

import typer

from rich.table import Table
from rich.progress import (
    Progress,
    SpinnerColumn,
    BarColumn,
    TextColumn,
    TaskProgressColumn,
    TimeElapsedColumn
)

from repomind.embeddings import (
    create_embedding_provider
)

from repomind.indexing import (
    build_index,
    read_index_status
)

from repomind.storage import (
    IndexStatus,
    get_database_path
)

from repomind.utils.console import console


def display_status(
    root: Path,
    status: IndexStatus,
    elapsed: float | None = None
) -> None:
    """Display repository indexing statistics."""

    table = Table(
        title="RepoMind Index Summary"
    )

    table.add_column("Property")
    table.add_column("Value")

    database_path = get_database_path(root)

    database_size = (
        database_path.stat().st_size
        / (1024 * 1024)
    )

    rows = [
        ("Project", root.name),
        ("Indexed files", str(status.files)),
        ("Total chunks", str(status.chunks)),
        ("Stored embeddings", str(status.embeddings)),
        ("Skipped files", str(status.skipped_files)),
        ("Embedding model", status.model_name),
        ("Dimensions", str(status.dimensions)),
        ("Vector format", status.vector_format),
        ("Database size", f"{database_size:.2f} MiB"),
        ("Indexed at", status.indexed_at)
    ]

    if elapsed is not None:

        rows.append(
            ("Indexing time", f"{elapsed:.2f}s")
        )

    for key, value in rows:

        table.add_row(key, value)

    console.print(table)

    console.print(
        f"\nDatabase: {database_path}",
        markup=False
    )


def execute_indexing(
    path: Path,
    rebuild: bool
) -> None:
    """Run the indexing pipeline with terminal progress."""

    start_time = time.perf_counter()

    provider = create_embedding_provider(
        offline=True
    )

    try:

        with Progress(
            SpinnerColumn(),
            TextColumn("{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            TimeElapsedColumn(),
            console=console
        ) as progress:

            task = progress.add_task(
                "Preparing repository...",
                total=None
            )

            def update(
                completed: int,
                total: int,
                file_path: str
            ):

                progress.update(
                    task,
                    completed=completed,
                    total=total,
                    description="Indexing files"
                )

            status = build_index(
                root=path,
                provider=provider,
                rebuild=rebuild,
                on_progress=update
            )

            progress.update(
                task,
                description="Index complete",
                total=1,
                completed=1
            )

        elapsed = time.perf_counter() - start_time

        display_status(
            path,
            status,
            elapsed
        )

        console.print(
            "\n[green]Repository indexed successfully.[/green]"
        )

    except Exception as error:

        console.print(
            f"Indexing failed: {error}",
            markup=False
        )

        raise typer.Exit(code=1) from error


def init(
    path: Path = typer.Argument(
        Path("."),
        exists=True,
        file_okay=False,
        resolve_path=True
    )
):
    """Initialize and index a repository."""

    execute_indexing(
        path=path,
        rebuild=False
    )


def index(
    path: Path = typer.Argument(
        Path("."),
        exists=True,
        file_okay=False,
        resolve_path=True
    )
):
    """Rebuild an existing repository index."""

    execute_indexing(
        path=path,
        rebuild=True
    )


def status(
    path: Path = typer.Argument(
        Path("."),
        exists=True,
        file_okay=False,
        resolve_path=True
    )
):
    """Display repository indexing statistics."""

    try:

        result = read_index_status(path)

        display_status(
            path,
            result
        )

    except Exception as error:

        console.print(
            f"Unable to read index: {error}",
            markup=False
        )

        raise typer.Exit(code=1) from error