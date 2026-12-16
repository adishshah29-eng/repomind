from pathlib import Path
from hashlib import sha256
from dataclasses import dataclass, replace
import sqlite3

from repomind.scanner import FileInfo
from repomind.scanner.repository import MAX_FILE_SIZE

from repomind.scanner.ignore_rules import (
    is_link_or_junction
)

from repomind.chunker import chunk_file

from repomind.embeddings import EmbeddingProvider

from repomind.storage import (
    insert_file,
    insert_chunk,
    insert_embedding
)


@dataclass(frozen=True)
class SourceFile:
    """A validated source file ready for indexing."""

    file: FileInfo
    content: str
    content_hash: str


def read_source(
    root: Path,
    file: FileInfo
) -> SourceFile | None:
    """Read and validate a repository source file."""

    current = root

    for part in Path(file.path).parts:

        current = current / part

        if is_link_or_junction(current):

            raise RuntimeError(
                f"Unsafe source path: {file.path}"
            )

    if not current.resolve().is_relative_to(root):

        raise RuntimeError(
            f"Source path outside repository: {file.path}"
        )

    if not current.is_file():

        raise RuntimeError(
            f"Source is not a regular file: {file.path}"
        )

    with current.open("rb") as source:

        raw_content = source.read(
            MAX_FILE_SIZE + 1
        )

    if len(raw_content) > MAX_FILE_SIZE:

        raise RuntimeError(
            f"File exceeded size limit: {file.path}"
        )

    try:

        content = raw_content.decode(
            "utf-8-sig"
        )

    except UnicodeDecodeError:

        return None

    if "\x00" in content:

        return None

    content_hash = sha256(
        raw_content
    ).hexdigest()

    actual_file = replace(
        file,
        size=len(raw_content)
    )

    return SourceFile(
        file=actual_file,
        content=content,
        content_hash=content_hash
    )


def store_source(
    connection: sqlite3.Connection,
    source: SourceFile,
    provider: EmbeddingProvider,
    dimensions: int
) -> int:
    """Chunk, embed and persist a validated source file."""

    insert_file(
        connection,
        source.file,
        source.content_hash
    )

    chunks = chunk_file(
        file_path=source.file.path,
        language=source.file.language,
        content=source.content
    )

    if not chunks:

        return 0

    vectors = provider.embed_documents(
        chunk.embedding_text
        for chunk in chunks
    )

    count = 0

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

        count += 1

    return count