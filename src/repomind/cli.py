from pathlib import Path
from collections import Counter
import sqlite3
import sys
import time

import typer

from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from repomind import __version__
from repomind.scanner import scan_repository

from repomind.chunker import chunk_file
from rich.text import Text

app = typer.Typer(
    name="repomind",
    help="Local codebase intelligence for AI agents.",
    no_args_is_help=True,
)

console = Console()


@app.callback(invoke_without_command=True)
def main(
    version: bool = typer.Option(
        False,
        "--version",
        is_eager=True,
        help="Display RepoMind version."
    )
):
    """RepoMind command-line interface."""

    if version:
        console.print(f"RepoMind {__version__}")
        raise typer.Exit()


@app.command()
def doctor():
    """Check system and dependency compatibility."""

    table = Table(title="RepoMind System Diagnostics")

    table.add_column("Component")
    table.add_column("Status")

    table.add_row(
        "RepoMind",
        __version__
    )

    table.add_row(
        "Python",
        sys.version.split()[0]
    )

    table.add_row(
        "SQLite",
        sqlite3.sqlite_version
    )

    fts_supported = True

    try:

        with sqlite3.connect(":memory:") as connection:

            connection.execute(
                "CREATE VIRTUAL TABLE test "
                "USING fts5(content)"
            )

        table.add_row(
            "SQLite FTS5",
            "[green]Supported[/green]"
        )

    except sqlite3.OperationalError:

        fts_supported = False

        table.add_row(
            "SQLite FTS5",
            "[red]Not supported[/red]"
        )

    table.add_row(
        "Working Directory",
        str(Path.cwd())
    )

    console.print(table)

    if not fts_supported:
        raise typer.Exit(code=1)

    console.print(
        "\n[green]System checks passed.[/green]"
    )


@app.command()
def scan(
    path: Path = typer.Argument(
        Path("."),
        exists=True,
        file_okay=False,
        resolve_path=True,
        help="Project directory to scan."
    ),
    show_files: bool = typer.Option(
        False,
        "--show-files",
        help="Display every eligible file."
    )
):
    """Scan a repository and discover indexable files."""

    console.print(
        Panel(
            f"Project: {path.name}\n"
            f"Location: {path}",
            title="RepoMind Scanner",
            border_style="cyan"
        )
    )

    start_time = time.perf_counter()

    with console.status("Scanning repository..."):

        files = scan_repository(path)

    elapsed = time.perf_counter() - start_time

    language_counts = Counter(
        file.language for file in files
    )

    total_size = sum(
        file.size for file in files
    )

    table = Table(title="Detected Languages")

    table.add_column("Language")
    table.add_column("Files", justify="right")

    for language, count in language_counts.most_common():

        table.add_row(
            language,
            str(count)
        )

    console.print(table)

    if show_files:

        file_table = Table(title="Eligible Files")

        file_table.add_column("Path")
        file_table.add_column("Language")
        file_table.add_column("Size")

        for file in files:

            file_table.add_row(
                file.path,
                file.language,
                f"{file.size / 1024:.2f} KB"
            )

        console.print(file_table)

    console.print(
        Panel(
            f"Eligible files: {len(files)}\n"
            f"Source size: {total_size / 1024:.2f} KB\n"
            f"Scan duration: {elapsed:.3f} seconds",
            title="Scan Complete",
            border_style="green"
        )
    )

@app.command("chunks")
def inspect_chunks(
    path: Path = typer.Argument(
        Path("."),
        exists=True,
        file_okay=False,
        resolve_path=True,
        help="Project directory to inspect."
    ),
    limit: int = typer.Option(
        20,
        "--limit",
        min=1,
        help="Maximum number of chunks to display."
    ),
    show_content: bool = typer.Option(
        False,
        "--show-content",
        help="Display source code inside each chunk."
    )
):
    """Parse and preview intelligent repository chunks."""

    files = scan_repository(path)

    table = Table(title="RepoMind Chunk Explorer")

    table.add_column("File")
    table.add_column("Symbol")
    table.add_column("Type")
    table.add_column("Lines")
    table.add_column("Characters")

    preview = []

    total_chunks = 0
    skipped_files = 0
    total_chars = 0

    start_time = time.perf_counter()

    with console.status("Parsing and chunking files..."):

        for file in files:

            full_path = path / file.path

            try:

                content = full_path.read_text(
                    encoding="utf-8-sig"
                )

                if "\x00" in content:
                    skipped_files += 1
                    continue

            except (OSError, UnicodeError):

                skipped_files += 1
                continue

            chunks = chunk_file(
                file_path=file.path,
                language=file.language,
                content=content
            )

            total_chunks += len(chunks)

            total_chars += sum(
                chunk.char_count
                for chunk in chunks
            )

            remaining = limit - len(preview)

            if remaining > 0:
                preview.extend(
                    chunks[:remaining]
                )

    for chunk in preview:

        table.add_row(
            Text(chunk.file_path),
            Text(chunk.symbol or "—"),
            chunk.kind,
            f"{chunk.start_line}-{chunk.end_line}",
            str(chunk.char_count)
        )

    console.print(table)

    if show_content:

        for chunk in preview:

            console.rule(
                Text(
                    f"{chunk.file_path}:"
                    f"{chunk.start_line}-"
                    f"{chunk.end_line}"
                )
            )

            console.print(
                chunk.content,
                markup=False,
                highlight=False
            )

    elapsed = time.perf_counter() - start_time

    average_size = (
        total_chars / total_chunks
        if total_chunks
        else 0
    )

    console.print(
        Panel(
            f"Files scanned: {len(files)}\n"
            f"Files skipped: {skipped_files}\n"
            f"Total chunks: {total_chunks}\n"
            f"Chunks displayed: {len(preview)}\n"
            f"Average chunk size: {average_size:.0f} characters\n"
            f"Processing time: {elapsed:.3f} seconds",
            title="Chunking Complete",
            border_style="green"
        )
    )

if __name__ == "__main__":
    app()