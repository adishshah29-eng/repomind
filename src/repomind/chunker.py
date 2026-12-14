from hashlib import sha256

from repomind.models import Chunk, Symbol
from repomind.parser import extract_symbols


# Initial chunk size settings.
MAX_LINES = 60
MAX_CHARS = 1200


def generate_chunk_id(
    file_path: str,
    start_line: int,
    end_line: int,
    content: str
) -> str:
    """Generate a deterministic identifier for a chunk."""

    value = (
        f"{file_path}:"
        f"{start_line}:"
        f"{end_line}:"
        f"{content}"
    )

    return sha256(
        value.encode("utf-8")
    ).hexdigest()


def split_region(
    file_path: str,
    language: str,
    lines: list[str],
    start: int,
    end: int,
    symbol: Symbol | None
) -> list[Chunk]:
    """Split a source region into reasonably sized chunks."""

    chunks = []

    position = start

    while position < end:

        stop = position
        char_count = 0

        while stop < end:

            line_length = len(lines[stop]) + 1

            exceeds_limit = (
                stop - position >= MAX_LINES
                or char_count + line_length > MAX_CHARS
            )

            if stop > position and exceeds_limit:
                break

            char_count += line_length

            stop += 1

        content = "\n".join(
            lines[position:stop]
        )

        # Avoid generating chunks containing only whitespace.
        if content.strip():

            start_line = position + 1
            end_line = stop

            chunk = Chunk(
                id=generate_chunk_id(
                    file_path,
                    start_line,
                    end_line,
                    content
                ),
                file_path=file_path,
                language=language,
                symbol=symbol.name if symbol else None,
                kind=symbol.kind if symbol else "context",
                start_line=start_line,
                end_line=end_line,
                content=content
            )

            chunks.append(chunk)

        position = stop

    return chunks


def chunk_file(
    file_path: str,
    language: str,
    content: str
) -> list[Chunk]:
    """Create syntax-aware chunks from a source file."""

    # Normalize Windows and Unix line endings.
    content = content.replace(
        "\r\n", "\n"
    ).replace(
        "\r", "\n"
    )

    if not content.strip():
        return []

    lines = content.split("\n")

    if lines[-1] == "":
        lines.pop()

    symbols = extract_symbols(
        file_path,
        content
    )

    # Assign each source line to its enclosing symbol.
    owners: list[Symbol | None] = [
        None
    ] * len(lines)

    for symbol in symbols:

        start = max(
            0,
            symbol.start_line - 1
        )

        end = min(
            len(lines),
            symbol.end_line
        )

        for position in range(start, end):
            owners[position] = symbol

    chunks = []

    region_start = 0

    while region_start < len(lines):

        owner = owners[region_start]

        region_end = region_start + 1

        # Group consecutive lines belonging to the same symbol.
        while (
            region_end < len(lines)
            and owners[region_end] == owner
        ):
            region_end += 1

        chunks.extend(
            split_region(
                file_path=file_path,
                language=language,
                lines=lines,
                start=region_start,
                end=region_end,
                symbol=owner
            )
        )

        region_start = region_end

    return chunks