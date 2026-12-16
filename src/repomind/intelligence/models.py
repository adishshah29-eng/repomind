from dataclasses import dataclass


@dataclass(frozen=True)
class DependencyEdge:

    source: str
    target: str
    kind: str = "import"


@dataclass(frozen=True)
class DependencyGraph:

    nodes: tuple[str, ...]
    edges: tuple[DependencyEdge, ...]
    skipped_files: tuple[str, ...]


@dataclass(frozen=True)
class DependencyMatch:

    file_path: str
    distance: int
