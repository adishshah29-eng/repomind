import sqlite3
from pathlib import Path

from repomind.scanner.ignore_rules import (
    is_link_or_junction
)


INDEX_DIRECTORY = ".repomind"
DATABASE_NAME = "index.db"


def get_database_path(root: Path) -> Path:
    """Return the database path for a repository."""

    root = root.resolve()

    directory = root / INDEX_DIRECTORY
    database = directory / DATABASE_NAME

    for path in (directory, database):

        if path.exists() or path.is_symlink():

            if is_link_or_junction(path):

                raise ValueError(
                    f"Unsafe index path: {path}"
                )

    return database


def ensure_index_directory(directory: Path) -> None:
    """Create the index directory and keep it out of Git."""

    directory.mkdir(
        parents=True,
        exist_ok=True
    )

    try:

        with (directory / ".gitignore").open(
            "x",
            encoding="utf-8"
        ) as ignore_file:

            ignore_file.write("*\n")

    except FileExistsError:

        pass


def connect_database(
    root: Path,
    read_only: bool = False
) -> sqlite3.Connection:
    """Open a connection to a project's SQLite index."""

    database_path = get_database_path(root)

    if read_only:

        if not database_path.is_file():

            raise FileNotFoundError(
                "Repository index not found. "
                "Run 'repomind init' first."
            )

        connection = sqlite3.connect(
            database_path.as_uri() + "?mode=ro",
            uri=True,
            timeout=30
        )

    else:

        ensure_index_directory(database_path.parent)

        connection = sqlite3.connect(
            database_path,
            timeout=30
        )

    connection.row_factory = sqlite3.Row

    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    return connection