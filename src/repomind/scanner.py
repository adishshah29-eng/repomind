from pathlib import Path
from dataclasses import dataclass
import os
import stat

from pathspec import GitIgnoreSpec


# Directories that should never be indexed by default.
IGNORED_DIRECTORIES = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    ".repomind",
    ".next",
    ".nuxt",
    ".cache",
    ".idea",
    ".vscode",
    "dist",
    "build",
    "coverage",
    "vendor",
}


# Supported file extensions and their languages.
LANGUAGES = {
    ".py": "Python",
    ".js": "JavaScript",
    ".jsx": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".html": "HTML",
    ".css": "CSS",
    ".scss": "SCSS",
    ".json": "JSON",
    ".md": "Markdown",
    ".txt": "Text",
    ".yaml": "YAML",
    ".yml": "YAML",
    ".toml": "TOML",
    ".xml": "XML",
    ".sql": "SQL",
    ".java": "Java",
    ".go": "Go",
    ".rs": "Rust",
    ".cpp": "C++",
    ".c": "C",
    ".h": "C/C++",
    ".cs": "C#",
    ".php": "PHP",
    ".rb": "Ruby",
    ".vue": "Vue",
    ".svelte": "Svelte",
    ".sh": "Shell",
    ".ps1": "PowerShell",
}


SPECIAL_FILES = {
    "dockerfile": "Docker",
    "makefile": "Makefile",
    "gemfile": "Ruby",
}


SENSITIVE_FILES = {
    ".env",
    ".npmrc",
    ".pypirc",
    "credentials.json",
    "secrets.json",
    "id_rsa",
    "id_ed25519",
}


SENSITIVE_EXTENSIONS = {
    ".pem",
    ".key",
    ".p12",
    ".pfx",
}


GENERATED_FILES = {
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "uv.lock",
}


# Maximum eligible file size: 1 MB.
MAX_FILE_SIZE = 1024 * 1024


@dataclass(frozen=True)
class FileInfo:
    """Metadata describing an eligible project file."""

    path: str
    language: str
    size: int
    extension: str

    """
    FileInfo(
    path="src/components/Login.tsx",
    language="TypeScript",
    size=4096,
    extension=".tsx"
    ) 
"""


def is_link_or_junction(path: Path) -> bool:
    """Prevent scanning through symbolic links or Windows junctions."""

    info = path.lstat()

    attributes = getattr(info, "st_file_attributes", 0)

    reparse_flag = getattr(
        stat,
        "FILE_ATTRIBUTE_REPARSE_POINT",
        0
    )

    return (
        stat.S_ISLNK(info.st_mode)
        or bool(attributes & reparse_flag)
    )


def load_ignore_rules(path: Path) -> GitIgnoreSpec:
    """Load a gitignore-style file."""

    if path.exists() and not is_link_or_junction(path):
        lines = path.read_text(
            encoding="utf-8-sig"
        ).splitlines()

        return GitIgnoreSpec.from_lines(lines)

    return GitIgnoreSpec.from_lines([])


def matches_ignore_rules(
    path: Path,
    rules: list,
    is_directory: bool = False
) -> bool:
    """Apply ignore rules relative to their respective directories."""

    ignored = False

    for base, spec in rules:

        relative_path = path.relative_to(base).as_posix()

        if is_directory:
            relative_path += "/"

        result = spec.check_file(relative_path)

        if result.include is not None:
            ignored = result.include

    return ignored


def is_sensitive(path: Path) -> bool:
    """Identify common sensitive filenames."""

    name = path.name.lower()

    return (
        name in SENSITIVE_FILES
        or name.startswith(".env.")
        or path.suffix.lower() in SENSITIVE_EXTENSIONS
    )


def detect_language(path: Path) -> str | None:
    """Identify a supported language."""

    return SPECIAL_FILES.get(
        path.name.lower()
    ) or LANGUAGES.get(
        path.suffix.lower()
    )


def scan_repository(root: Path) -> list[FileInfo]:
    """Scan a project and return metadata for eligible files."""

    root = root.resolve()

    if not root.is_dir():
        raise NotADirectoryError(root)

    results = []

    custom_rules = load_ignore_rules(
        root / ".repomindignore"
    )

    def walk(directory: Path, inherited_rules: list):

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

                # Never follow links or junctions.
                if is_link_or_junction(path):
                    continue

                # Handle directories.
                if entry.is_dir(follow_symlinks=False):

                    if entry.name.lower() in IGNORED_DIRECTORIES:
                        continue

                    if entry.name.lower().endswith(".egg-info"):
                        continue

                    if matches_ignore_rules(
                        path,
                        active_rules,
                        is_directory=True
                    ):
                        continue

                    walk(path, git_rules)

                    continue

                # Handle regular files.
                if not entry.is_file(follow_symlinks=False):
                    continue

                if is_sensitive(path):
                    continue

                if path.name.lower() in GENERATED_FILES:
                    continue

                if matches_ignore_rules(path, active_rules):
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
                        path=path.relative_to(root).as_posix(),
                        language=language,
                        size=size,
                        extension=path.suffix.lower(),
                    )
                )

    walk(root, [])

    return sorted(
        results,
        key=lambda file: file.path
    )