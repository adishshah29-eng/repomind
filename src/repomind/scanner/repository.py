from pathlib import Path
from dataclasses import dataclass
import os

from .file_types import detect_language

from .ignore_rules import (
    is_link_or_junction,
    is_ignored_directory,
    is_generated_file,
    is_sensitive,
    load_ignore_rules,
    matches_ignore_rules,
)


MAX_FILE_SIZE = 1024 * 1024


@dataclass(frozen=True)
class FileInfo:
    """Metadata describing an eligible project file."""

    path: str
    language: str
    size: int
    extension: str


def scan_repository(root: Path) -> list[FileInfo]:
    """Discover eligible files in a repository."""

    root = root.resolve()

    if not root.is_dir():
        raise NotADirectoryError(root)

    results = []

    custom_rules = load_ignore_rules(
        root / ".repomindignore"
    )

    def walk(
        directory: Path,
        inherited_rules: list
    ):

        local_rules = load_ignore_rules(
            directory / ".gitignore"
        )

        git_rules = inherited_rules + [
            (directory, local_rules)
        ]

        active_rules = git_rules + [
            (root, custom_rules)
        ]

        with os.scandir(directory) as entries:

            for entry in entries:

                path = Path(entry.path)

                if is_link_or_junction(path):
                    continue

                if entry.is_dir(
                    follow_symlinks=False
                ):

                    if is_ignored_directory(path):
                        continue

                    if matches_ignore_rules(
                        path,
                        active_rules,
                        is_directory=True
                    ):
                        continue

                    walk(path, git_rules)

                    continue

                if not entry.is_file(
                    follow_symlinks=False
                ):
                    continue

                if is_sensitive(path):
                    continue

                if is_generated_file(path):
                    continue

                if matches_ignore_rules(
                    path,
                    active_rules
                ):
                    continue

                language = detect_language(path)

                if language is None:
                    continue

                size = entry.stat(
                    follow_symlinks=False
                ).st_size

                if size > MAX_FILE_SIZE:
                    continue

                results.append(
                    FileInfo(
                        path=path.relative_to(
                            root
                        ).as_posix(),
                        language=language,
                        size=size,
                        extension=path.suffix.lower()
                    )
                )

    walk(root, [])

    return sorted(
        results,
        key=lambda file: file.path
    )