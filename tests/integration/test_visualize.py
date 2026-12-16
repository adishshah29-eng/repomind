import numpy as np
from typer.testing import CliRunner

from repomind.cli import app
from repomind.embeddings import EmbeddingProvider
from repomind.indexing import build_index
from repomind.intelligence.projection import (
    collect_points,
    project_3d,
    render_page,
)


class FakeProvider(EmbeddingProvider):

    model_name = "visualize-test-model"
    dimension = 3

    def embed_documents(self, documents):
        for number, _ in enumerate(documents, start=1):
            yield np.array([number, 1, 0], dtype=np.float32)

    def embed_query(self, query):
        return np.array([1, 0, 0], dtype=np.float32)


def test_projection_handles_tiny_and_identical_input():

    for vectors in (np.ones((1, 8)), np.ones((5, 8))):
        points, kept = project_3d(vectors)
        assert points.shape == (len(vectors), 3)
        assert np.all(points == 0)
        assert kept == 0


def test_visualize_skips_stale_files_and_omits_source(tmp_path):

    for name in ("keep", "stale"):
        (tmp_path / f"{name}.py").write_text(
            f"def {name}():\n    return 'PRIVATE_BODY'\n",
            encoding="utf-8",
        )

    build_index(tmp_path, FakeProvider())
    (tmp_path / "stale.py").write_text("x = 1\n", encoding="utf-8")

    result = CliRunner().invoke(
        app, ["visualize", "--path", str(tmp_path), "--no-open"]
    )

    assert result.exit_code == 0, result.output

    data = collect_points(tmp_path)
    page = (tmp_path / ".repomind" / "embeddings.html").read_text("utf-8")

    assert {p["file"] for p in data["points"]} == {"keep.py"}
    assert data["stale"] == 1
    assert "PRIVATE_BODY" not in page


def test_file_names_cannot_close_the_script():

    page = render_page({"points": ["</script><b>"]})

    assert "</script><b>" not in page
