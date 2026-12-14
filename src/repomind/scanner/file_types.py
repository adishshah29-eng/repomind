from pathlib import Path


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


def detect_language(path: Path) -> str | None:
    """Identify the language of a supported file."""

    return SPECIAL_FILES.get(
        path.name.lower()
    ) or LANGUAGES.get(
        path.suffix.lower()
    )