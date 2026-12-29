import shutil
from pathlib import Path

import pytest

from kubedryrun import exams as exams_module, session, store
from kubedryrun.grade import Grade, Result

from fakes import Clock, FakeHost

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


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def world(tmp_path, monkeypatch, exams):
    """Exams without clusters. What they ask the hosts for is written down."""
    monkeypatch.setattr(store, "STORE", tmp_path / "store")
    monkeypatch.setattr(exams_module, "EXAMS", exams)
    done = []
    monkeypatch.setattr(session, "ensure_all", lambda exam, names: {name: FakeHost(name) for name in names})
    monkeypatch.setattr(session, "reset_host", lambda exam, host: done.append(("reset", host.name)))
    monkeypatch.setattr(session, "start", lambda host, scenario: done.append(("start", host.name, scenario.name)))
    monkeypatch.setattr(session, "grade", lambda host, scenario, wait: Grade([Result(False, 4, "all", "")], 4))
    monkeypatch.setattr(session, "footprints", lambda host, scenarios: {s.name: "as it was" for s in scenarios})
    monkeypatch.setattr(session, "wake", FakeHost)
    return done
