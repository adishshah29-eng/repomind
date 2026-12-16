import typer

from repomind import __version__

from repomind.commands.doctor import doctor
from repomind.commands.scan import scan
from repomind.commands.chunks import inspect_chunks

from repomind.utils.console import console
from repomind.commands.embeddings import (
    model_setup,
    embed_demo
)

from repomind.commands.index import (
    init,
    index,
    status
)

from repomind.commands.search import search

from repomind.commands.visualize import visualize

from repomind.commands.serve import serve

from repomind.commands.intelligence import (
    tree,
    deps,
)

from repomind.commands.memory import (
    remember,
    memories,
    forget,
)

app = typer.Typer(
    name="repomind",
    help="Local codebase intelligence for AI agents.",
    no_args_is_help=True,
)


@app.callback(invoke_without_command=True)
def main(
    version: bool = typer.Option(
        False,
        "--version",
        is_eager=True,
        help="Display RepoMind version."
    )
):
    """RepoMind command-line interface."""

    if version:
        console.print(f"RepoMind {__version__}")
        raise typer.Exit()


# Register commands.

app.command("doctor")(doctor)
app.command("scan")(scan)
app.command("chunks")(inspect_chunks)

app.command("model-setup")(model_setup)
app.command("embed-demo")(embed_demo)

app.command("init")(init)
app.command("index")(index)
app.command("status")(status)

app.command("search")(search)

app.command("visualize")(visualize)

app.command("serve")(serve)

app.command("tree")(tree)
app.command("deps")(deps)

app.command("remember")(remember)
app.command("memories")(memories)
app.command("forget")(forget)

if __name__ == "__main__":
    app()