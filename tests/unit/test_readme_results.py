import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "benchmarks"))

import report  # noqa: E402


def test_readme_results_match_the_measured_files():

    assert report.current_section() == report.build().strip()
