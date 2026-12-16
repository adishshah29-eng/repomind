"""Shared helpers for the benchmark scripts."""

import ast
import ctypes
import io
import json
import os
import platform
import subprocess
import tarfile
from pathlib import Path

BENCHMARKS = Path(__file__).resolve().parent
ROOT = BENCHMARKS.parent
RESULTS = BENCHMARKS / "results"
MODEL = "BAAI/bge-small-en-v1.5"


def load_queries() -> dict:
    return json.loads((BENCHMARKS / "queries.json").read_text("utf-8"))


def export_commit(
    commit: str, destination: Path, repository: Path = ROOT
) -> None:
    """Write the files of one Git commit into an empty directory."""

    archive = subprocess.run(
        ["git", "-c", "core.autocrlf=false", "archive", commit],
        cwd=repository,
        check=True,
        capture_output=True,
    ).stdout

    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(destination, filter="data")


def symbol_lines(root: Path, file_path: str, symbol: str) -> tuple[int, int]:
    """Line range of a dotted function or class name."""

    node = ast.parse((root / file_path).read_text("utf-8-sig"))

    for name in symbol.split("."):
        node = next(
            child
            for child in ast.walk(node)
            if child is not node
            and isinstance(
                child,
                (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef),
            )
            and child.name == name
        )

    return node.lineno, node.end_lineno


def expected_ranges(root: Path, query: dict) -> list[tuple[str, int, int]]:
    return [
        (item["file"], *symbol_lines(root, item["file"], item["symbol"]))
        for item in query["expected"]
    ]


def is_hit(file_path: str, start: int, end: int, expected: list) -> bool:
    return any(
        file_path == name and start <= last and end >= first
        for name, first, last in expected
    )


def total_memory_bytes() -> int:

    if os.name == "nt":

        class Status(ctypes.Structure):
            _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
                (name, ctypes.c_ulonglong)
                for name in ("total", "a", "b", "c", "d", "e", "f")
            ]

        status = Status()
        status.length = ctypes.sizeof(status)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
        return status.total

    return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")


def environment() -> dict:
    return {
        "os": platform.platform(),
        "processor": platform.processor(),
        "logical_cpus": os.cpu_count(),
        "ram_gib": round(total_memory_bytes() / 2**30, 1),
        "python": platform.python_version(),
        "model": MODEL,
    }


def save(name: str, data: dict) -> None:
    """Write JSON; a bare name goes to benchmarks/results/."""

    path = RESULTS / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
