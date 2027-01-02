import shutil
from pathlib import Path

import pytest

from kubedryrun import exams as exams_module, proxy, session, store
from kubedryrun.grade import Grade, Result

from fakes import Clock, FakeHost

DEMO = Path(__file__).parent / "exams"

# The skill "serving" is in both exams, so its name alone does not make a scenario count for this one
CAFE = """domains:
  beans: {title: Beans, weight: 40, skills: {grinding: Grind the beans}}
  bar: {title: At the Bar, weight: 60, skills: {steaming: Steam the milk, serving: Serve the coffee}}
"""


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
def cafe(exams, change):
    """A second exam. It has no scenario of its own, but "boil-water" counts for it too."""
    text = (exams / "demo/exam.yaml").read_text()
    (exams / "cafe").mkdir()
    (exams / "cafe/exam.yaml").write_text(text[: text.index("domains:")].replace("tea0", "cafe0").replace("Tea", "Coffee") + CAFE)
    change("demo/kettle/boil-water/meta.yaml", "minutes: 3", "minutes: 3\nalso: {cafe: [steaming, serving]}")
    return exams


@pytest.fixture
def way_out(tmp_path, monkeypatch):
    """way_out(HTTPS_PROXY="...", certificates="...") is how somebody behind a proxy starts ./dryrun."""
    monkeypatch.setattr(proxy, "CERTIFICATES", tmp_path / "certificates.pem")

    def start(certificates="", **settings):
        for name in proxy.NAMES:
            for spelling in (name, name.lower()):
                monkeypatch.setenv(spelling, settings.get(spelling, ""))
        proxy.CERTIFICATES.unlink(missing_ok=True)
        if certificates:
            proxy.CERTIFICATES.write_text(certificates)

    start()
    return start


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def world(tmp_path, monkeypatch, exams):
    """Exams without clusters. What they ask the hosts for is written down."""
    monkeypatch.setattr(store, "STORE", tmp_path / "store")
    monkeypatch.setattr(exams_module, "EXAMS", exams)
    done = []
    monkeypatch.setattr(session, "room_for_own", lambda exam: len(exam.own_hosts))
    monkeypatch.setattr(session, "ensure_all", lambda exam, names: {name: FakeHost(name) for name in names})
    monkeypatch.setattr(session, "reset_host", lambda exam, host: done.append(("reset", host.name)))
    monkeypatch.setattr(session, "start", lambda host, scenario: done.append(("start", host.name, scenario.name)))
    monkeypatch.setattr(session, "grade", lambda host, scenario, wait: Grade([Result(False, 4, "all", "")], 4))
    monkeypatch.setattr(session, "footprints", lambda host, scenarios: {s.name: "as it was" for s in scenarios})
    monkeypatch.setattr(session, "wake", FakeHost)
    return done
