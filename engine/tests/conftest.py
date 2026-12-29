import shutil
from pathlib import Path

import pytest

DEMO = Path(__file__).parent / "exams"


@pytest.fixture
def exams(tmp_path):
    """A copy of the made-up exam that a test may change."""
    return Path(shutil.copytree(DEMO, tmp_path / "exams"))


@pytest.fixture
def change(exams):
    """change("demo/exam.yaml", "old", "new") replaces text in a copied file."""

    def replace(path, old, new):
        file = exams / path
        text = file.read_text()
        assert old in text, f"{old!r} is not in {path}"
        file.write_text(text.replace(old, new, 1))

    return replace
