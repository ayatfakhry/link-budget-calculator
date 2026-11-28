import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_page_is_current_and_numbers_come_from_results():
    page = (ROOT / "docs" / "index.html").read_text()
    out = subprocess.run([sys.executable, str(ROOT / "dashboard" / "build_static.py"), "--stdout"], capture_output=True,
                         text=True, check=True).stdout
    assert out == page, "docs/index.html is stale: run dashboard/build_static.py"
    rg = json.loads((ROOT / "results" / "validation_range.json").read_text())
    assert f"{rg['n_samples']} ISS samples" in page


def test_readme_numbers_match_results():
    text = (ROOT / "README.md").read_text()
    rg = json.loads((ROOT / "results" / "validation_range.json").read_text())
    assert f"{rg['n_samples']} samples" in text
    assert f"largest difference {rg['max_rel_diff'] * 100:.2f} percent" in text
    assert f"median {rg['median_rel_diff'] * 100:.2f} percent" in text
