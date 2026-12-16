import webbrowser
from pathlib import Path

import typer

from repomind.intelligence.projection import collect_points, render_page
from repomind.storage import get_database_path
from repomind.utils.console import console


def visualize(
    path: Path = typer.Option(
        Path("."),
        "--path",
        exists=True,
        file_okay=False,
        resolve_path=True,
        help="Repository directory.",
    ),
    open_page: bool = typer.Option(True, "--open/--no-open"),
):
    """Show the indexed embeddings as a 3D picture in the browser."""

    try:

        data = collect_points(path)
        output = get_database_path(path).parent / "embeddings.html"
        output.write_text(render_page(data), encoding="utf-8")

    except Exception as error:

        typer.echo(f"Visualization failed: {error}", err=True)
        raise typer.Exit(1) from error

    console.print(f"{len(data['points'])} points written to {output}", soft_wrap=True)

    if open_page:
        webbrowser.open(output.as_uri())
