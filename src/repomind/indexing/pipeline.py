from pathlib import Path
from hashlib import sha256
from datetime import datetime, timezone
from contextlib import closing
from dataclasses import replace
from collections.abc import Callable

from repomind.scanner import scan_repository

from repomind.scanner.repository import MAX_FILE_SIZE

from repomind.scanner.ignore_rules import (
    is_link_or_junction
)

from repomind.chunker import chunk_file

from repomind.embeddings import (
    EmbeddingProvider
)

from repomind.storage import (
    VECTOR_FORMAT,
    IndexStatus,
    connect_database,
    get_database_path,
    initialize_schema,
    validate_schema,
    insert_file,
    insert_chunk,
    insert_embedding,
    save_index_metadata,
    get_index_status
)


CHUNKING_VERSION = 1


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
    """Build a persistent index for a local repository."""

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

        # One transaction protects the entire build.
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
                    "Use 'repomind index' to rebuild it."
                )

            if rebuild and not existing_index:

                raise RuntimeError(
                    "No completed index found. "
                    "Run 'repomind init' first."
                )

            # Phase 4 uses a full rebuild.
            # Foreign keys remove dependent records.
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

                full_path = root / file.path

                if (
                    is_link_or_junction(full_path)
                    or not full_path.resolve().is_relative_to(root)
                ):

                    raise RuntimeError(
                        f"Unsafe source path: {file.path}"
                    )

                with full_path.open("rb") as source:

                    raw_content = source.read(
                        MAX_FILE_SIZE + 1
                    )

                if len(raw_content) > MAX_FILE_SIZE:

                    raise RuntimeError(
                        f"File exceeded size limit "
                        f"during indexing: {file.path}"
                    )

                try:

                    content = raw_content.decode(
                        "utf-8-sig"
                    )

                except UnicodeDecodeError:

                    skipped_files += 1

                    if on_progress:

                        on_progress(
                            number,
                            total_files,
                            file.path
                        )

                    continue

                if "\x00" in content:

                    skipped_files += 1

                    if on_progress:

                        on_progress(
                            number,
                            total_files,
                            file.path
                        )

                    continue

                content_hash = sha256(
                    raw_content
                ).hexdigest()

                actual_file = replace(
                    file,
                    size=len(raw_content)
                )

                insert_file(
                    connection,
                    actual_file,
                    content_hash
                )

                chunks = chunk_file(
                    file_path=file.path,
                    language=file.language,
                    content=content
                )

                if chunks:

                    vectors = provider.embed_documents(
                        chunk.embedding_text
                        for chunk in chunks
                    )

                    for chunk, vector in zip(
                        chunks,
                        vectors,
                        strict=True
                    ):

                        insert_chunk(
                            connection,
                            chunk
                        )

                        insert_embedding(
                            connection,
                            chunk.id,
                            vector,
                            dimensions
                        )

                if on_progress:

                    on_progress(
                        number,
                        total_files,
                        file.path
                    )

            indexed_at = datetime.now(
                timezone.utc
            ).isoformat()

            save_index_metadata(
                connection=connection,
                model_name=provider.model_name,
                dimensions=dimensions,
                vector_format=VECTOR_FORMAT,
                chunking_version=CHUNKING_VERSION,
                indexed_at=indexed_at,
                skipped_files=skipped_files
            )

            status = get_index_status(connection)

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