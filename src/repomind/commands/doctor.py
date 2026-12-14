from pathlib import Path
import sqlite3
import sys

import typer
from rich.table import Table

from repomind import __version__
from repomind.utils.console import console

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

