import sqlite3


SCHEMA_VERSION = 2


SCHEMA_STATEMENTS = (

    """
    CREATE TABLE files (
        path TEXT PRIMARY KEY,
        language TEXT NOT NULL,
        size INTEGER NOT NULL,
        content_hash TEXT NOT NULL
    )
    """,

    """
    CREATE TABLE chunks (
        id TEXT PRIMARY KEY,

        file_path TEXT NOT NULL,
        language TEXT NOT NULL,
        symbol TEXT,
        kind TEXT NOT NULL,

        start_line INTEGER NOT NULL,
        end_line INTEGER NOT NULL,

        content TEXT NOT NULL,

        CHECK (start_line >= 1),
        CHECK (end_line >= start_line),

        FOREIGN KEY (file_path)
            REFERENCES files(path)
            ON DELETE CASCADE
    )
    """,

    """
    CREATE TABLE embeddings (
        chunk_id TEXT PRIMARY KEY,
        vector BLOB NOT NULL,

        FOREIGN KEY (chunk_id)
            REFERENCES chunks(id)
            ON DELETE CASCADE
    )
    """,

    """
    CREATE TABLE index_metadata (
        id INTEGER PRIMARY KEY CHECK (id = 1),

        model_name TEXT NOT NULL,
        dimensions INTEGER NOT NULL
            CHECK (dimensions > 0),

        vector_format TEXT NOT NULL,
        chunking_version INTEGER NOT NULL,

        indexed_at TEXT NOT NULL,
        skipped_files INTEGER NOT NULL
    )
    """,

    """
    CREATE INDEX idx_chunks_file_path
    ON chunks(file_path)
    """,

    """
    CREATE INDEX idx_chunks_symbol
    ON chunks(symbol)
    """,

)

FTS_SCHEMA_STATEMENTS = (

    """
    CREATE VIRTUAL TABLE chunks_fts USING fts5(
        chunk_id UNINDEXED,
        file_path,
        symbol,
        content,
        tokenize='unicode61'
    )
    """,

    """
    CREATE TRIGGER chunks_fts_insert
    AFTER INSERT ON chunks
    BEGIN
        INSERT INTO chunks_fts (
            chunk_id,
            file_path,
            symbol,
            content
        )
        VALUES (
            new.id,
            new.file_path,
            COALESCE(new.symbol, ''),
            new.content
        );
    END
    """,

    """
    CREATE TRIGGER chunks_fts_delete
    AFTER DELETE ON chunks
    BEGIN
        DELETE FROM chunks_fts
        WHERE chunk_id = old.id;
    END
    """,

    """
    CREATE TRIGGER chunks_fts_update
    AFTER UPDATE ON chunks
    BEGIN
        DELETE FROM chunks_fts
        WHERE chunk_id = old.id;

        INSERT INTO chunks_fts (
            chunk_id,
            file_path,
            symbol,
            content
        )
        VALUES (
            new.id,
            new.file_path,
            COALESCE(new.symbol, ''),
            new.content
        );
    END
    """,

    """
    INSERT INTO chunks_fts (
        chunk_id,
        file_path,
        symbol,
        content
    )
    SELECT
        id,
        file_path,
        COALESCE(symbol, ''),
        content
    FROM chunks
    """

)

def initialize_schema(
    connection: sqlite3.Connection
) -> None:
    """Create or migrate the repository index schema."""

    current_version = connection.execute(
        "PRAGMA user_version"
    ).fetchone()[0]

    if current_version == SCHEMA_VERSION:
        return

    if current_version not in (0, 1):

        raise RuntimeError(
            f"Unsupported database schema version: "
            f"{current_version}"
        )

    # Create the original schema for new databases.
    if current_version == 0:

        existing_tables = connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
            """
        ).fetchall()

        if existing_tables:

            raise RuntimeError(
                "The database contains an unknown schema."
            )

        for statement in SCHEMA_STATEMENTS:

            connection.execute(statement)

    # Upgrade version 0 or version 1 to version 2.
    for statement in FTS_SCHEMA_STATEMENTS:

        connection.execute(statement)

    connection.execute(
        f"PRAGMA user_version = {SCHEMA_VERSION}"
    )


def validate_schema(
    connection: sqlite3.Connection
) -> None:
    """Ensure the database uses a supported schema."""

    version = connection.execute(
        "PRAGMA user_version"
    ).fetchone()[0]

    if version != SCHEMA_VERSION:

        raise RuntimeError(
            f"Unsupported index schema: {version}. "
            f"Expected: {SCHEMA_VERSION}."
        )