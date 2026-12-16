"""Build the README results section from benchmarks/results/.

    python benchmarks/report.py          print the section
    python benchmarks/report.py --write  update README.md

tests/unit/test_readme_results.py fails if README.md differs.
"""

import json
import sys
from pathlib import Path

BENCHMARKS = Path(__file__).resolve().parent
README = BENCHMARKS.parent / "README.md"
START, END = "<!-- results:start -->", "<!-- results:end -->"


def load(name: str) -> dict | None:
    path = BENCHMARKS / "results" / name
    return json.loads(path.read_text("utf-8")) if path.exists() else None


def tool_note(agent: dict) -> str:

    runs = [r for r in agent["runs"] if r["arm"] == "with_repomind"]

    if not all("tools" in r for r in runs):
        return "Which tools the agent called was not recorded."

    used = sum(
        any(n.startswith("mcp__repomind__") for n in r["tools"]) for r in runs
    )
    return f"RepoMind tools were called in {used} of {len(runs)} runs."


def agent_table(agent: dict) -> list[str]:

    without = agent["totals"]["without_repomind"]
    with_ = agent["totals"]["with_repomind"]
    by_task = {}

    for run in agent["runs"]:
        by_task.setdefault(run["task"], {})[run["arm"]] = run["input_tokens"]

    fewer = sum(
        t["with_repomind"] < t["without_repomind"] for t in by_task.values()
    )
    change = with_["total_input_tokens"] / without["total_input_tokens"] - 1
    lines = [
        f"On `{agent['repository']}` (commit `{agent['commit'][:7]}`): "
        f"{without['runs']} questions, each asked once per setup, model "
        f"`{agent['model']}`.",
        "",
        "| Measure | Without | With RepoMind |",
        "|---|---|---|",
    ]

    for key, label in (
        ("total_input_tokens", "Input tokens, total (incl. cached)"),
        ("median_input_tokens", "Input tokens, median"),
        ("total_output_tokens", "Output tokens, total"),
        ("median_turns", "Turns, median"),
        ("total_cost_usd", "Cost in USD, total"),
        ("median_seconds", "Seconds, median"),
        ("named_expected_file", "Answers naming the expected file"),
    ):
        a, b = without[key], with_[key]
        if key == "total_cost_usd":
            a, b = f"{a:.2f}", f"{b:.2f}"
        else:
            a, b = f"{a:,}", f"{b:,}"
        lines.append(f"| {label} | {a} | {b} |")

    lines += [
        "",
        f"With RepoMind, total input tokens were {abs(change):.0%} "
        f"**{'higher' if change > 0 else 'lower'}**, although "
        f"{fewer} of {len(by_task)} questions used fewer. **This run does "
        "not show a token saving.** Cost is affected by which run warmed the "
        "prompt cache. " + tool_note(agent),
    ]
    return lines


def private_table(data: dict) -> list[str]:

    base = data["without_repomind"]["input_tokens"]
    rows = (
        ("Without RepoMind", data["without_repomind"]),
        ("Connected, but never called", data["connected_not_used"]),
        ("Claude told to use it", data["told_to_use"]),
    )
    lines = [
        "",
        f"On {data['repository']}: {data['questions']} questions, one run "
        f"per setup, model `{data['model']}`.",
        "",
        "| Setup | Input tokens, total | Change | Used RepoMind "
        "| Named expected file |",
        "|---|---|---|---|---|",
    ]

    for label, row in rows:
        change = row["input_tokens"] / base - 1
        lines.append(
            f"| {label} | {row['input_tokens']:,} | {change:+.0%} "
            f"| {row['used_repomind']}/{data['questions']} "
            f"| {row['named_expected_file']}/{data['questions']} |"
        )

    lines += [
        "",
        "**This is an early result, not a proven saving.** The run where "
        "RepoMind was never called differed from the baseline by about as "
        "much, so a gap of this size can be ordinary run-to-run variation. "
        "The raw files are private, so you cannot check this table.",
    ]
    return lines


def build() -> str:

    retrieval = load("retrieval.json")
    context = load("context.json")
    speed = load("performance.json")
    env = speed["environment"]
    lines = [
        f"Measured on commit `{retrieval['commit']}` of this repository "
        f"({retrieval['files']} files, {retrieval['chunks']} chunks), on "
        f"{env['os']}, {env['processor']} ({env['logical_cpus']} logical "
        f"CPUs, {env['ram_gib']} GiB RAM), CPU only, model "
        f"`{env['model']}`.",
        "",
        f"### Finding the right code ({retrieval['queries']} questions)",
        "",
        "Tests and docs excluded from results (the default for agents):",
        "",
        "| Mode | Hit@1 | Hit@3 | Hit@5 | MRR@5 |",
        "|---|---|---|---|---|",
    ]

    def table(source_only: bool) -> list[str]:
        return [
            f"| {r['mode']} | {r['hit_at_1']:.1%} | {r['hit_at_3']:.1%} "
            f"| {r['hit_at_5']:.1%} | {r['mrr_at_5']:.3f} |"
            for r in retrieval["runs"]
            if r["source_only"] is source_only
        ]

    lines += table(True)
    lines += [
        "",
        "Everything searched, including tests and docs:",
        "",
        "| Mode | Hit@1 | Hit@3 | Hit@5 | MRR@5 |",
        "|---|---|---|---|---|",
    ]
    lines += table(False)

    summary = context["summary"]
    single = summary["median_chars_when_repomind_found"]
    both = summary["when_both_found"]
    saving = 1 - both["repomind_response"] / both["top_keyword_files"]

    lines += [
        "",
        "### How much the agent has to read",
        "",
        "Median characters, hybrid search. Tokens were not measured here.",
        "",
        "| Comparison | RepoMind response | Whole files |",
        "|---|---|---|",
        f"| Top {context['top_keyword_files']} files by keyword match "
        f"({both['queries']} questions where both found the answer) "
        f"| {both['repomind_response']:,} | {both['top_keyword_files']:,} |",
        f"| Only the correct file, as if already known "
        f"({summary['repomind_found']} questions) "
        f"| {single['repomind_response']:,} "
        f"| {single['only_the_right_file']:,} |",
        "",
        f"Against opening the top keyword matches, RepoMind returns "
        f"{saving:.0%} fewer characters. Against an agent that already "
        "knows the one correct file, it returns **more**: files in this "
        "repository are small. RepoMind found the answer for "
        f"{summary['repomind_found']} of {summary['queries']} questions; "
        f"the keyword file ranking for {summary['keyword_files_found']}.",
        "",
        "### Speed and size",
        "",
        "| Measure | Median | Runs |",
        "|---|---|---|",
    ]

    labels = {
        "full_index": ("Full index", "s"),
        "unchanged_refresh": ("Refresh, nothing changed", "s"),
        "one_file_refresh": ("Refresh, one file changed", "s"),
        "cold_cli_search": ("CLI search, new process", "s"),
        "warm_mcp_search": ("MCP search, server running", "ms"),
        "peak_memory_full_index": ("Peak memory, full index", "MiB"),
        "peak_memory_search": ("Peak memory, CLI search", "MiB"),
    }

    for key, (label, unit) in labels.items():
        value = speed["results"][key]
        lines.append(f"| {label} | {value['median']} {unit} | {value['runs']} |")

    lines.append(
        f"| Index database size | {speed['results']['database_mib']} MiB | 1 |"
    )
    lines += ["", "### Claude Code with and without RepoMind", ""]
    measured = sorted((BENCHMARKS / "results").glob("agent_ab*.json"))

    if not measured:
        lines.append(
            "Not measured yet. No claim is made about agent token use or "
            "task success. The script is `benchmarks/run_agent_ab.py`."
        )

    for path in measured:
        agent = load(path.name)
        if "without_repomind" in agent["totals"]:
            lines += agent_table(agent)

    private = load("private_repo_summary.json")

    if private:
        lines += private_table(private)

    return "\n".join(lines)


def current_section() -> str:
    text = README.read_text("utf-8")
    return text.split(START)[1].split(END)[0].strip()


if __name__ == "__main__":

    if "--write" in sys.argv:
        text = README.read_text("utf-8")
        head, rest = text.split(START)
        tail = rest.split(END)[1]
        README.write_text(
            f"{head}{START}\n{build()}\n{END}{tail}",
            encoding="utf-8",
            newline="\n",
        )
    else:
        print(build())
