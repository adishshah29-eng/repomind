from pathlib import Path
from collections import Counter
import time

import typer
from rich.table import Table
from rich.panel import Panel

from repomind.scanner import scan_repository
from repomind.utils.console import console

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
