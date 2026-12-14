from pathlib import Path
import time

import typer
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

from repomind.scanner import scan_repository
from repomind.chunker import chunk_file
from repomind.utils.console import console

def inspect_chunks(
    path: Path = typer.Argument(
        Path("."),
        exists=True,
        file_okay=False,
        resolve_path=True,
        help="Project directory to inspect."
    ),
    limit: int = typer.Option(
        20,
        "--limit",
        min=1,
        help="Maximum number of chunks to display."
    ),
    show_content: bool = typer.Option(
        False,
        "--show-content",
        help="Display source code inside each chunk."
    )
):
    """Parse and preview intelligent repository chunks."""

    files = scan_repository(path)

    table = Table(title="RepoMind Chunk Explorer")

    table.add_column("File")
    table.add_column("Symbol")
    table.add_column("Type")
    table.add_column("Lines")
    table.add_column("Characters")

    preview = []

    total_chunks = 0
    skipped_files = 0
    total_chars = 0

    start_time = time.perf_counter()

    with console.status("Parsing and chunking files..."):

        for file in files:

            full_path = path / file.path

            try:

                content = full_path.read_text(
                    encoding="utf-8-sig"
                )

                if "\x00" in content:
                    skipped_files += 1
                    continue

            except (OSError, UnicodeError):

                skipped_files += 1
                continue

            chunks = chunk_file(
                file_path=file.path,
                language=file.language,
                content=content
            )

            total_chunks += len(chunks)

            total_chars += sum(
                chunk.char_count
                for chunk in chunks
            )

            remaining = limit - len(preview)

            if remaining > 0:
                preview.extend(
                    chunks[:remaining]
                )

    for chunk in preview:

        table.add_row(
            Text(chunk.file_path),
            Text(chunk.symbol or "—"),
            chunk.kind,
            f"{chunk.start_line}-{chunk.end_line}",
            str(chunk.char_count)
        )

    console.print(table)

    if show_content:

        for chunk in preview:

            console.rule(
                Text(
                    f"{chunk.file_path}:"
                    f"{chunk.start_line}-"
                    f"{chunk.end_line}"
                )
            )

            console.print(
                chunk.content,
                markup=False,
                highlight=False
            )

    elapsed = time.perf_counter() - start_time

    average_size = (
        total_chars / total_chunks
        if total_chunks
        else 0
    )
