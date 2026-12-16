import ast

from pathlib import Path, PurePosixPath
from collections import defaultdict, deque
from importlib.util import resolve_name
from dataclasses import asdict

from repomind.scanner import scan_repository
from repomind.indexing.files import read_source

from .models import (
    DependencyEdge,
    DependencyGraph,
    DependencyMatch,
)


def module_name(file_path: str) -> str:

    path = PurePosixPath(file_path)

    parts = list(path.with_suffix("").parts)

    if parts and parts[0] == "src":
        parts = parts[1:]

    if parts and parts[-1] == "__init__":
        parts.pop()

    return ".".join(parts)


def build_module_map(files) -> dict[str, set[str]]:

    modules = defaultdict(set)

    for file in files:

        if file.path.endswith(".py"):

            name = module_name(file.path)

            if name:
                modules[name].add(file.path)

    return dict(modules)


def resolve_module(
    name: str,
    modules: dict[str, set[str]],
) -> str | None:

    matches = modules.get(name, set())

    if len(matches) != 1:
        return None

    return next(iter(matches))


def extract_imports(
    tree: ast.AST,
    file_path: str,
    modules: dict[str, set[str]],
) -> set[str]:

    current_module = module_name(file_path)

    if file_path.endswith("__init__.py"):
        package = current_module
    else:
        package = current_module.rpartition(".")[0]

    dependencies = set()

    for node in ast.walk(tree):

        if isinstance(node, ast.Import):

            for alias in node.names:

                target = resolve_module(
                    alias.name,
                    modules,
                )

                if target:
                    dependencies.add(target)

        elif isinstance(node, ast.ImportFrom):

            base = node.module or ""

            if node.level:

                relative_name = (
                    "." * node.level + base
                )

                try:

                    base = resolve_name(
                        relative_name,
                        package,
                    )

                except (ImportError, ValueError):

                    continue

            for alias in node.names:

                candidate = (
                    f"{base}.{alias.name}"
                    if base
                    else alias.name
                )

                target = resolve_module(
                    candidate,
                    modules,
                )

                if target is None:

                    target = resolve_module(
                        base,
                        modules,
                    )

                if target:
                    dependencies.add(target)

    dependencies.discard(file_path)

    return dependencies


def build_dependency_graph(
    root: Path,
) -> DependencyGraph:

    root = root.resolve()

    if not root.is_dir():
        raise NotADirectoryError(root)

    files = [
        file
        for file in scan_repository(root)
        if file.path.endswith(".py")
    ]

    modules = build_module_map(files)

    nodes = sorted(
        file.path
        for file in files
    )

    edges = set()

    skipped_files = []

    for file in files:

        try:

            source = read_source(
                root,
                file,
            )

            if source is None:

                skipped_files.append(file.path)

                continue

            tree = ast.parse(
                source.content,
                filename=file.path,
            )

        except (
            OSError,
            SyntaxError,
            ValueError,
            RuntimeError,
        ):

            skipped_files.append(file.path)

            continue

        dependencies = extract_imports(
            tree=tree,
            file_path=file.path,
            modules=modules,
        )

        for target in dependencies:

            edges.add(
                (file.path, target)
            )

    return DependencyGraph(

        nodes=tuple(nodes),

        edges=tuple(
            DependencyEdge(
                source=source,
                target=target,
            )
            for source, target in sorted(edges)
        ),

        skipped_files=tuple(
            sorted(skipped_files)
        ),
    )


def dependency_report(
    root: Path,
    file_path: str,
    direction: str = "outgoing",
    depth: int = 1,
    limit: int = 100,
) -> dict:

    if direction not in {
        "outgoing",
        "incoming",
    }:

        raise ValueError(
            "Direction must be outgoing or incoming"
        )

    if not 1 <= depth <= 10:

        raise ValueError(
            "Depth must be between 1 and 10"
        )

    if not 1 <= limit <= 500:

        raise ValueError(
            "Limit must be between 1 and 500"
        )

    file_path = file_path.replace("\\", "/")

    graph = build_dependency_graph(root)

    if file_path not in graph.nodes:

        raise ValueError(
            "Python file not found or excluded"
        )

    adjacency = defaultdict(set)

    for edge in graph.edges:

        if direction == "outgoing":

            adjacency[edge.source].add(
                edge.target
            )

        else:

            adjacency[edge.target].add(
                edge.source
            )

    visited = {file_path}

    queue = deque([
        (file_path, 0)
    ])

    results = []

    truncated = False

    while queue:

        current, distance = queue.popleft()

        if distance >= depth:
            continue

        for target in sorted(
            adjacency[current]
        ):

            if target in visited:
                continue

            if len(results) >= limit:

                truncated = True

                break

            visited.add(target)

            next_distance = distance + 1

            results.append(
                DependencyMatch(
                    file_path=target,
                    distance=next_distance,
                )
            )

            queue.append(
                (target, next_distance)
            )

        if truncated:
            break

    return {

        "file_path": file_path,

        "direction": direction,

        "depth": depth,

        "count": len(results),

        "results": [
            asdict(result)
            for result in results
        ],

        "truncated": truncated,

        "graph_nodes": len(graph.nodes),

        "graph_edges": len(graph.edges),

        "skipped_files": len(
            graph.skipped_files
        ),
    }