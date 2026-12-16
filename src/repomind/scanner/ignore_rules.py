from pathlib import Path
import stat

from pathspec import GitIgnoreSpec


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


SENSITIVE_FILES = {
    ".env",
    ".npmrc",
    ".pypirc",
    "credentials.json",
    "secrets.json",
    "secrets.yaml",
    "secrets.yml",
    "secrets.toml",
    ".netrc",
    "id_ecdsa",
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


def is_link_or_junction(path: Path) -> bool:
    """Prevent traversal through links and junctions."""

    info = path.lstat()

    attributes = getattr(
        info,
        "st_file_attributes",
        0
    )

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
    """Load gitignore-style patterns."""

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

    ignored = False

    for base, spec in rules:

        relative_path = path.relative_to(
            base
        ).as_posix()

        if is_directory:
            relative_path += "/"

        result = spec.check_file(relative_path)

        if result.include is not None:
            ignored = result.include

    return ignored


def is_sensitive(path: Path) -> bool:

    name = path.name.lower()

    return (
        name in SENSITIVE_FILES
        or name.startswith(".env.")
        or path.suffix.lower() in SENSITIVE_EXTENSIONS
    )


def is_ignored_directory(path: Path) -> bool:

    name = path.name.lower()

    return (
        name in IGNORED_DIRECTORIES
        or name.endswith(".egg-info")
    )


def is_generated_file(path: Path) -> bool:

    return path.name.lower() in GENERATED_FILES