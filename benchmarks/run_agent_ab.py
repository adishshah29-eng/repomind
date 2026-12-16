"""Claude Code with and without RepoMind on the same questions.

This uses your Claude account, costs money or quota, and sends the
benchmarked code to Anthropic. Run it yourself:

    python benchmarks/run_agent_ab.py --dry-run
    python benchmarks/run_agent_ab.py

Another repository needs a local clone and a task file in the same format as
queries.json ("commit", "queries" with "expected" files):

    python benchmarks/run_agent_ab.py --name scrapy \\
        --repo PATH_TO_CLONE --tasks benchmarks/tasks_scrapy.json

Raw outputs go to benchmarks/results/agent_ab<_name>/, the summary to
benchmarks/results/agent_ab<_name>.json. Use --out for a private repository,
and --work to keep the copies and index between attempts.
"""

import argparse
import json
import shutil
import statistics
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from common import RESULTS, ROOT, export_commit, load_queries, save

# Question ids from queries.json.
TASK_IDS = [1, 2, 5, 9, 11, 14, 19, 33, 36, 41]

# The project instruction suggested in docs/mcp.md.
INSTRUCTION = (
    "Use the RepoMind search_code and find_symbol tools to locate code.\n"
    "Read the current source before editing. "
    "Call refresh_index after changes.\n"
)

# Added to the system prompt by --force: a much stronger instruction.
FORCE = (
    "You must locate code with the RepoMind tools: load search_code and "
    "find_symbol with ToolSearch and call them before any Grep, Glob or Read."
)

READ_TOOLS = ["Read", "Grep", "Glob"]
MCP_TOOLS = [
    f"mcp__repomind__{name}"
    for name in (
        "search_code",
        "find_symbol",
        "get_file_context",
        "get_repository_tree",
        "get_dependencies",
        "analyze_impact",
    )
]


def command(claude: str, question: str, config: Path, arm: str, args) -> list:

    tools = READ_TOOLS + (MCP_TOOLS if arm.startswith("with_repomind") else [])
    prompt = (
        f"{question}\nAnswer briefly and name the file path(s) that "
        "implement it. Do not change any files."
    )
    built = [
        claude, "-p", prompt,
        "--output-format", "stream-json", "--verbose",
        "--strict-mcp-config", "--mcp-config", str(config),
        "--allowedTools", ",".join(tools),
        "--disallowedTools", "Bash,PowerShell,Edit,Write,Agent,WebSearch,WebFetch",
        "--max-budget-usd", str(args.max_budget_usd),
        # Keep personal settings, plugins and skills out of both arms.
        "--setting-sources", "project",
        "--disable-slash-commands",
        "--no-session-persistence",
    ]

    if args.force:
        built += ["--append-system-prompt", FORCE]

    if args.model:
        built += ["--model", args.model]

    return built


def parse(output: str) -> tuple[dict, list[str]]:
    """The final result and the tool names called, from stream-json output."""

    result, tools = None, {}

    for line in output.splitlines():
        event = json.loads(line)
        if event.get("type") == "result":
            result = event
        elif event.get("type") == "assistant":
            for block in event["message"]["content"]:
                if block["type"] == "tool_use":
                    tools[block["id"]] = block["name"]

    if result is None:
        raise ValueError("No result in Claude output:\n" + output[-2000:])

    return result, list(tools.values())


def prepare(spec: dict, source: Path, work: Path) -> dict:
    """Two copies of the commit, one of them indexed."""

    repo, plain = work / "repo", work / "plain"
    folders = {"without_repomind": plain, "with_repomind": repo}

    if not repo.exists():
        repo.mkdir(parents=True)
        export_commit(spec["commit"], repo, source)

        # Remove agent notes, agent settings and secrets for both arms.
        for name in ("AGENTS.md", "CLAUDE.md", "CONTEXT.md", "progress.md",
                     "prompt_to_start_new_ai_agent.md"):
            (repo / name).unlink(missing_ok=True)
        for folder in list(repo.rglob(".claude")):
            shutil.rmtree(folder)
        for file in list(repo.rglob(".env*")):
            if file.is_file() and not file.name.endswith(".example"):
                file.unlink()

        # The baseline gets its own copy, so it never sees an index.
        shutil.copytree(repo, plain)

    action = "index" if (repo / ".repomind" / "index.db").exists() else "init"
    subprocess.run(
        [sys.executable, "-m", "repomind.cli", action, str(repo)], check=True
    )
    return folders


def measure(raw: dict, expected: list[str]) -> dict:
    """Pull the numbers out of one result. A missing field is an error."""

    usage = raw["usage"]
    answer = raw.get("result", "").replace("\\", "/")

    return {
        "failed": bool(raw.get("is_error")),
        "input_tokens": usage["input_tokens"]
        + usage.get("cache_creation_input_tokens", 0)
        + usage.get("cache_read_input_tokens", 0),
        "output_tokens": usage["output_tokens"],
        "turns": raw["num_turns"],
        "cost_usd": raw["total_cost_usd"],
        "seconds": raw["duration_ms"] / 1000,
        # Automatic check only. Read the raw answers to judge them.
        "names_expected_file": any(n in answer for n in expected),
    }


def main() -> None:

    parser = argparse.ArgumentParser()
    parser.add_argument("--claude", default=shutil.which("claude"))
    parser.add_argument("--model", default=None)
    parser.add_argument("--max-budget-usd", type=float, default=1.0)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--repo", type=Path, default=ROOT)
    parser.add_argument("--tasks", type=Path, default=None)
    parser.add_argument("--name", default=None)
    parser.add_argument("--out", type=Path, default=RESULTS)
    parser.add_argument("--work", type=Path, default=None)
    parser.add_argument("--prepare-only", action="store_true")
    # Runs only the RepoMind arm, with INSTRUCTION in its CLAUDE.md.
    parser.add_argument("--instruction", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--only", type=int, default=None, help="one task id")
    args = parser.parse_args()

    if args.force and not args.instruction:
        sys.exit("--force needs --instruction, which runs only the RepoMind arm.")

    if (args.tasks is None) != (args.name is None):
        sys.exit("--tasks and --name go together.")

    if not args.claude:
        sys.exit("Claude CLI not found. Pass --claude PATH.")

    if args.tasks:
        spec = json.loads(args.tasks.read_text("utf-8"))
        tasks = spec["queries"]
        label = f"agent_ab_{args.name}"
    else:
        spec = load_queries()
        tasks = [q for q in spec["queries"] if q["id"] in TASK_IDS]
        label = "agent_ab"

    if args.only:
        tasks = [q for q in tasks if q["id"] == args.only]

    with tempfile.TemporaryDirectory() as folder:

        work = args.work.resolve() if args.work else Path(folder).resolve()

        if args.prepare_only:
            prepare(spec, args.repo, work)
            return

        folders = (
            {"without_repomind": work / "plain", "with_repomind": work / "repo"}
            if args.dry_run
            else prepare(spec, args.repo, work)
        )
        repo = folders["with_repomind"]
        work = Path(folder)

        configs = {
            "without_repomind": work / "without.json",
            "with_repomind": work / "with.json",
        }
        configs["without_repomind"].write_text('{"mcpServers": {}}')
        configs["with_repomind"].write_text(json.dumps({
            "mcpServers": {"repomind": {
                "command": sys.executable,
                "args": ["-m", "repomind.cli", "serve", "--path", str(repo)],
            }}
        }))

        if args.instruction:
            label += "_forced" if args.force else "_instructed"
            if args.only:
                label += "_trial"
            configs = {
                "with_repomind_instructed": configs["with_repomind"]
            }
            folders = {"with_repomind_instructed": repo}
            if not args.dry_run:
                (repo / "CLAUDE.md").write_text(INSTRUCTION, encoding="utf-8")

        if args.dry_run:
            for arm, config in configs.items():
                print(arm, command(args.claude, tasks[0]["query"], config,
                                   arm, args))
            print(f"{len(tasks) * len(configs)} runs")
            return

        raw_folder = args.out / label
        raw_folder.mkdir(parents=True, exist_ok=True)
        rows = []

        for number, task in enumerate(tasks):

            # Alternate the order so neither arm always goes first.
            arms = list(configs)
            if number % 2:
                arms.reverse()

            for arm in arms:

                print(f"task {task['id']} {arm} ...", flush=True)
                output = subprocess.run(
                    command(args.claude, task["query"], configs[arm], arm, args),
                    cwd=folders[arm],
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                ).stdout
                result, tools = parse(output)
                (raw_folder / f"task{task['id']}_{arm}.json").write_text(
                    json.dumps({**result, "tool_calls": tools}, indent=1),
                    encoding="utf-8",
                )
                rows.append({
                    "task": task["id"],
                    "arm": arm,
                    **measure(result, [e["file"] for e in task["expected"]]),
                    "tools": tools,
                })

    totals = {}

    for arm in configs:
        chosen = [r for r in rows if r["arm"] == arm]
        totals[arm] = {
            "runs": len(chosen),
            **{
                f"total_{key}": sum(r[key] for r in chosen)
                for key in ("input_tokens", "output_tokens", "cost_usd")
            },
            "failed": sum(r["failed"] for r in chosen),
            "named_expected_file": sum(
                r["names_expected_file"] for r in chosen
            ),
            **{
                f"median_{key}": statistics.median(r[key] for r in chosen)
                for key in ("input_tokens", "output_tokens", "turns",
                            "cost_usd", "seconds")
            },
        }

    save(args.out / f"{label}.json", {
        "measured_at": datetime.now(timezone.utc).isoformat(),
        "commit": spec["commit"],
        "repository": args.name or "repomind",
        "model": args.model or "CLI default",
        "totals": totals,
        "runs": rows,
    })
    print(json.dumps(totals, indent=1))
    used = sum(
        any(n.startswith("mcp__repomind__") for n in r["tools"])
        for r in rows if r["arm"].startswith("with_repomind")
    )
    print(f"RepoMind tools were called in {used} runs with RepoMind")


if __name__ == "__main__":
    main()
