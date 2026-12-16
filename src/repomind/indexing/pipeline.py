from pathlib import Path
from datetime import datetime, timezone
from contextlib import closing
from collections.abc import Callable

from repomind.core.versions import CHUNKING_VERSION
from repomind.scanner import scan_repository

from repomind.embeddings import EmbeddingProvider

from repomind.storage import (
    VECTOR_FORMAT,
    IndexStatus,
    connect_database,
    get_database_path,
    initialize_schema,
    validate_schema,
    save_index_metadata,
    get_index_status
)

from .files import (
    read_source,
    store_source
)


ProgressCallback = Callable[
    [int, int, str],
    None
]


def build_index(
    root: Path,
    provider: EmbeddingProvider,
    rebuild: bool = False,
    on_progress: ProgressCallback | None = None
) -> IndexStatus:
    """Build or completely rebuild a repository index."""

    root = root.resolve()

    if not root.is_dir():

        raise NotADirectoryError(root)

    database_path = get_database_path(root)

    if rebuild and not database_path.is_file():

        raise FileNotFoundError(
            "No existing index found. "
            "Run 'repomind init' first."
        )

    files = scan_repository(root)

    dimensions = provider.dimension

    skipped_files = 0

    with closing(
        connect_database(root)
    ) as connection:

        with connection:

            connection.execute(
                "BEGIN IMMEDIATE"
            )

            initialize_schema(connection)

            existing_index = connection.execute(
                """
                SELECT id
                FROM index_metadata
                WHERE id = 1
                """
            ).fetchone()

            if existing_index and not rebuild:

                raise RuntimeError(
                    "Repository is already indexed. "
                    "Use 'repomind index' to refresh it."
                )

            if rebuild and not existing_index:

                raise RuntimeError(
                    "No completed index found. "
                    "Run 'repomind init' first."
                )

            connection.execute(
                "DELETE FROM files"
            )

            connection.execute(
                "DELETE FROM index_metadata"
            )

            total_files = len(files)

            for number, file in enumerate(
                files,
                start=1
            ):

                source = read_source(
                    root,
                    file
                )

                if source is None:

                    skipped_files += 1

                else:

                    store_source(
                        connection=connection,
                        source=source,
                        provider=provider,
                        dimensions=dimensions
                    )

                if on_progress:

                    on_progress(
                        number,
                        total_files,
                        file.path
                    )

            save_index_metadata(
                connection=connection,
                model_name=provider.model_name,
                dimensions=dimensions,
                vector_format=VECTOR_FORMAT,
                chunking_version=CHUNKING_VERSION,
                indexed_at=datetime.now(
                    timezone.utc
                ).isoformat(),
                skipped_files=skipped_files
            )

            status = get_index_status(
                connection
            )

            if status.chunks != status.embeddings:

                raise RuntimeError(
                    "Chunk and embedding counts "
                    "do not match."
                )

        return status


def read_index_status(
    root: Path
) -> IndexStatus:
    """Read the status of a completed repository index."""

    with closing(
        connect_database(
            root,
            read_only=True
        )
    ) as connection:

        validate_schema(connection)

        return get_index_status(connection)