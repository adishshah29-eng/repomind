"""Indexing and search timings on a pinned commit.

Run from the repository root:  python benchmarks/run_performance.py
"""

import asyncio
import statistics
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from common import environment, export_commit, load_queries, save

RUNS = 5

# Runs a CLI command and prints that process's own peak memory.
CHILD = """
import sys
from repomind.cli import app
try:
    app(sys.argv[1:])
except SystemExit as exit:
    assert not exit.code, exit.code
if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes
    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
            (n, ctypes.c_size_t) for n in ("peak", "a", "b", "c", "d", "e", "f", "g")]
    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    get_process = ctypes.windll.kernel32.GetCurrentProcess
    get_process.restype = wintypes.HANDLE
    info = ctypes.windll.psapi.GetProcessMemoryInfo
    info.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
    assert info(get_process(), ctypes.byref(counters), counters.cb)
    peak = counters.peak
else:
    import resource
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    peak *= 1 if sys.platform == "darwin" else 1024
print("\\nPEAK", peak)
"""


def run_cli(*arguments: str) -> tuple[float, int]:
    """Seconds and peak bytes of one fresh CLI process."""

    start = time.perf_counter()
    result = subprocess.run(
        [sys.executable, "-c", CHILD, *arguments],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    seconds = time.perf_counter() - start

    return seconds, int(result.stdout.rsplit("PEAK", 1)[1])


def summary(samples: list[float], unit: str) -> dict:

    ordered = sorted(samples)

    return {
        "unit": unit,
        "runs": len(ordered),
        "median": round(statistics.median(ordered), 2),
        "min": round(ordered[0], 2),
        "max": round(ordered[-1], 2),
    }


async def warm_mcp(root: Path, queries: list[str]) -> list[float]:

    parameters = StdioServerParameters(
        command=sys.executable,
        args=["-m", "repomind.cli", "serve", "--path", str(root)],
    )

    async with stdio_client(parameters) as (reader, writer):
        async with ClientSession(reader, writer) as session:

            await session.initialize()
            await session.call_tool("search_code", {"query": "warm up"})

            times = []

            for query in queries:
                start = time.perf_counter()
                result = await session.call_tool(
                    "search_code", {"query": query}
                )
                times.append((time.perf_counter() - start) * 1000)
                assert not result.isError

            return times


def main() -> None:

    spec = load_queries()
    queries = [q["query"] for q in spec["queries"]]
    full, unchanged, one_file, cold, peaks_index, peaks_search = (
        [], [], [], [], [], []
    )

    with tempfile.TemporaryDirectory() as folder:

        root = Path(folder).resolve()
        export_commit(spec["commit"], root)
        path = str(root)

        for number in range(RUNS):

            command = ("init",) if number == 0 else ("index", "--rebuild")
            seconds, peak = run_cli(command[0], path, *command[1:])
            full.append(seconds)
            peaks_index.append(peak / 2**20)

        target = root / "src/repomind/retrieval/hybrid.py"
        original = target.read_text("utf-8")

        for number in range(RUNS):

            unchanged.append(run_cli("index", path)[0])

            target.write_text(
                f"{original}\n\ndef added_{number}():\n    return {number}\n",
                encoding="utf-8",
            )
            one_file.append(run_cli("index", path)[0])

            seconds, peak = run_cli("search", queries[number], "--path", path)
            cold.append(seconds)
            peaks_search.append(peak / 2**20)

        warm = asyncio.run(warm_mcp(root, queries))
        database = (root / ".repomind" / "index.db").stat().st_size / 2**20

    results = {
        "full_index": summary(full, "seconds, new process"),
        "unchanged_refresh": summary(unchanged, "seconds, new process"),
        "one_file_refresh": summary(one_file, "seconds, new process"),
        "cold_cli_search": summary(cold, "seconds, new process"),
        "warm_mcp_search": summary(warm, "milliseconds, stdio round trip"),
        "peak_memory_full_index": summary(peaks_index, "MiB"),
        "peak_memory_search": summary(peaks_search, "MiB"),
        "database_mib": round(database, 2),
    }

    save("performance.json", {
        "measured_at": datetime.now(timezone.utc).isoformat(),
        "environment": environment(),
        "commit": spec["commit"],
        "results": results,
    })

    for name, value in results.items():
        print(name, value)


if __name__ == "__main__":
    main()
