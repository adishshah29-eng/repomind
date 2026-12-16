import sqlite3

from pathlib import Path
from datetime import datetime, timezone
from contextlib import closing

from repomind.storage.database import (
    ensure_index_directory,
    get_database_path,
)
from repomind.scanner.ignore_rules import is_link_or_junction


MEMORY_KINDS = {
    "decision",
    "context",
    "handoff",
    "note",
}

MAX_TITLE_LENGTH = 200
MAX_CONTENT_LENGTH = 4000
MAX_QUERY_LENGTH = 200
MAX_RESULTS = 20


MEMORY_SCHEMA = """
CREATE TABLE IF NOT EXISTS memories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kind TEXT NOT NULL,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TEXT NOT NULL
)
"""


def get_memory_path(root: Path) -> Path:

    root = root.resolve()

    if not root.is_dir():
        raise NotADirectoryError(root)

    path = get_database_path(root).parent / "memory.db"

    if path.exists() or path.is_symlink():

        if is_link_or_junction(path):
            raise RuntimeError("Unsafe memory database path")

        if not path.is_file():
            raise RuntimeError("Invalid memory database path")

    return path


def connect_memory(
    root: Path,
    read_only: bool = False,
) -> sqlite3.Connection:

    path = get_memory_path(root)

    if read_only:

        connection = sqlite3.connect(
            f"{path.as_uri()}?mode=ro",
            uri=True,
            timeout=30,
        )

    else:

        ensure_index_directory(path.parent)

        connection = sqlite3.connect(
            path,
            timeout=30,
        )

    connection.row_factory = sqlite3.Row

    connection.create_function(
        "casefold",
        1,
        lambda value: value.casefold(),
        deterministic=True,
    )

    return connection


def has_memory_table(connection: sqlite3.Connection) -> bool:
    """A database can exist before its first successful save."""

    return connection.execute(
        "SELECT 1 FROM sqlite_master WHERE name = 'memories'"
    ).fetchone() is not None


def validate_kind(kind: str) -> str:

    kind = kind.strip().lower()

    if kind not in MEMORY_KINDS:

        raise ValueError(
            f"Invalid memory kind. Choose from: "
            f"{', '.join(sorted(MEMORY_KINDS))}"
        )

    return kind


def save_memory(
    root: Path,
    title: str,
    content: str,
    kind: str = "note",
) -> dict:

    title = title.strip()
    content = content.strip()
    kind = validate_kind(kind)

    if not title or len(title) > MAX_TITLE_LENGTH:

        raise ValueError(
            f"Title must contain 1-{MAX_TITLE_LENGTH} characters"
        )

    if not content or len(content) > MAX_CONTENT_LENGTH:

        raise ValueError(
            f"Content must contain 1-{MAX_CONTENT_LENGTH} characters"
        )

    created_at = datetime.now(
        timezone.utc
    ).isoformat()

    with closing(
        connect_memory(root)
    ) as connection:

        with connection:

            connection.execute(MEMORY_SCHEMA)

            cursor = connection.execute(
                """
                INSERT INTO memories (
                    kind,
                    title,
                    content,
                    created_at
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    kind,
                    title,
                    content,
                    created_at,
                ),
            )

            memory_id = cursor.lastrowid

    return {
        "id": memory_id,
        "kind": kind,
        "title": title,
        "content": content,
        "created_at": created_at,
    }


def search_memory(
    root: Path,
    query: str = "",
    kind: str | None = None,
    limit: int = 10,
) -> list[dict]:

    query = query.strip()

    if len(query) > MAX_QUERY_LENGTH:
        raise ValueError("Memory query is too long")

    if not 1 <= limit <= MAX_RESULTS:
        raise ValueError("Invalid memory result limit")

    if kind is not None:
        kind = validate_kind(kind)

    if not get_memory_path(root).is_file():
        return []

    conditions = []
    parameters = []

    if kind is not None:

        conditions.append("kind = ?")

        parameters.append(kind)

    terms = list(
        dict.fromkeys(
            query.casefold().split()
        )
    )

    for term in terms:

        conditions.append(
            """
            instr(
                casefold(title || ' ' || content),
                ?
            ) > 0
            """
        )

        parameters.append(term)

    sql = """
        SELECT
            id,
            kind,
            title,
            content,
            created_at
        FROM memories
    """

    if conditions:

        sql += (
            " WHERE "
            + " AND ".join(conditions)
        )

    sql += " ORDER BY id DESC LIMIT ?"

    parameters.append(limit)

    with closing(
        connect_memory(
            root,
            read_only=True,
        )
    ) as connection:

        if not has_memory_table(connection):
            return []

        rows = connection.execute(
            sql,
            parameters,
        ).fetchall()

        return [
            dict(row)
            for row in rows
        ]


def delete_memory(
    root: Path,
    memory_id: int,
) -> bool:

    if memory_id < 1:
        raise ValueError("Invalid memory ID")

    if not get_memory_path(root).is_file():
        return False

    with closing(
        connect_memory(root)
    ) as connection:

        if not has_memory_table(connection):
            return False

        with connection:

            cursor = connection.execute(
                "DELETE FROM memories WHERE id = ?",
                (memory_id,),
            )

            deleted = cursor.rowcount > 0

    return deleted