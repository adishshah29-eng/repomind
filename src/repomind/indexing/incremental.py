from pathlib import Path
from dataclasses import dataclass
from datetime import datetime, timezone
from contextlib import closing

from repomind.scanner import scan_repository

from repomind.embeddings import EmbeddingProvider

from repomind.storage import (
    VECTOR_FORMAT,
    IndexStatus,
    connect_database,
    get_database_path,
    validate_schema,
    get_index_status,
    get_file_hashes,
    delete_indexed_file,
    save_index_metadata
)

from .pipeline import (
    CHUNKING_VERSION,
    ProgressCallback
)

from .files import (
    read_source,
    store_source
)


@dataclass(frozen=True)
class IncrementalResult:
    """Statistics for an incremental index refresh."""

    status: IndexStatus

    added_files: int
    modified_files: int
    removed_files: int
    unchanged_files: int
    skipped_files: int

    generated_embeddings: int
    reused_embeddings: int

    @property
    def changed_files(self) -> int:

        return (
            self.added_files
            + self.modified_files
            + self.removed_files
        )


def refresh_index(
    root: Path,
    provider: EmbeddingProvider,
    on_progress: ProgressCallback | None = None
) -> IncrementalResult:
    """Update only new, changed or removed repository files."""

    root = root.resolve()

    if not root.is_dir():

        raise NotADirectoryError(root)

    database_path = get_database_path(root)

    if not database_path.is_file():

        raise FileNotFoundError(
            "Repository index not found. "
            "Run 'repomind init' first."
        )

    added_files = 0
    modified_files = 0
    removed_files = 0
    unchanged_files = 0
    skipped_files = 0

    generated_embeddings = 0

    dimensions = provider.dimension

    with closing(
        connect_database(root)
    ) as connection:

        with connection:

            connection.execute(
                "BEGIN IMMEDIATE"
            )

            validate_schema(connection)

            previous_status = get_index_status(
                connection
            )

            # Never mix incompatible embeddings.

            if previous_status.model_name != provider.model_name:

                raise ValueError(
                    "Embedding model mismatch. "
                    "Run 'repomind index --rebuild'."
                )

            if previous_status.dimensions != dimensions:

                raise ValueError(
                    "Embedding dimensions mismatch. "
                    "Run 'repomind index --rebuild'."
                )

            if previous_status.vector_format != VECTOR_FORMAT:

                raise ValueError(
                    "Vector format mismatch. "
                    "Run 'repomind index --rebuild'."
                )

            if previous_status.chunking_version != CHUNKING_VERSION:

                raise ValueError(
                    "Chunking version mismatch. "
                    "Run 'repomind index --rebuild'."
                )

            stored_hashes = get_file_hashes(
                connection
            )

            files = scan_repository(root)

            current_paths: set[str] = set()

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

                    if on_progress:

                        on_progress(
                            number,
                            total_files,
                            file.path
                        )

                    continue

                current_paths.add(
                    file.path
                )

                previous_hash = stored_hashes.get(
                    file.path
                )

                # CASE 1: Unchanged file

                if previous_hash == source.content_hash:

                    unchanged_files += 1

                else:

                    # CASE 2: Modified file

                    if previous_hash is not None:

                        delete_indexed_file(
                            connection,
                            file.path
                        )

                        modified_files += 1

                    # CASE 3: New file

                    else:

                        added_files += 1

                    generated_embeddings += store_source(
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

            # CASE 4: Deleted, newly ignored,
            # or no longer readable text files.

            removed_paths = (
                set(stored_hashes)
                - current_paths
            )

            for file_path in sorted(
                removed_paths
            ):

                delete_indexed_file(
                    connection,
                    file_path
                )

                removed_files += 1

            changed_files = (
                added_files
                + modified_files
                + removed_files
            )

            # Preserve the original index timestamp
            # when absolutely nothing has changed.

            if (
                changed_files > 0
                or skipped_files != previous_status.skipped_files
            ):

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

            reused_embeddings = (
                status.embeddings
                - generated_embeddings
            )

        return IncrementalResult(
            status=status,
            added_files=added_files,
            modified_files=modified_files,
            removed_files=removed_files,
            unchanged_files=unchanged_files,
            skipped_files=skipped_files,
            generated_embeddings=generated_embeddings,
            reused_embeddings=reused_embeddings
        )