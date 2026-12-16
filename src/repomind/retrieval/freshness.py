from pathlib import Path
from hashlib import sha256

from repomind.scanner import scan_repository

from repomind.scanner.repository import MAX_FILE_SIZE

from repomind.scanner.ignore_rules import (
    is_link_or_junction
)


class SourceFreshnessChecker:
    """Verify that indexed source files remain unchanged."""

    def __init__(self, root: Path):

        self.root = root.resolve()

        self.eligible_paths = {
            file.path
            for file in scan_repository(self.root)
        }

        self._hash_cache: dict[str, str | None] = {}

    def _current_hash(
        self,
        file_path: str
    ) -> str | None:
        """Calculate the current hash of an eligible source file."""

        if file_path not in self.eligible_paths:
            return None

        current = self.root

        try:

            for part in Path(file_path).parts:

                current = current / part

                if is_link_or_junction(current):
                    return None

            if not current.resolve().is_relative_to(
                self.root
            ):
                return None

            if not current.is_file():
                return None

            with current.open("rb") as source:

                content = source.read(
                    MAX_FILE_SIZE + 1
                )

            if len(content) > MAX_FILE_SIZE:
                return None

            return sha256(content).hexdigest()

        except (OSError, ValueError, RuntimeError):

            return None

    def is_fresh(
        self,
        file_path: str,
        indexed_hash: str
    ) -> bool:
        """Check whether current source matches indexed source."""

        if file_path not in self._hash_cache:

            self._hash_cache[file_path] = (
                self._current_hash(file_path)
            )

        current_hash = self._hash_cache[file_path]

        return (
            current_hash is not None
            and current_hash == indexed_hash
        )