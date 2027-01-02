import io
import sys
import time

import pytest

from kubedryrun import Problem, hosts, say, steps, store
from kubedryrun.hosts import Host

from fakes import Clock

KIND = """#!/bin/sh
cat > "$ASKED"
echo 'Creating cluster "kubedryrun-tea01" ...' >&2
echo ' • Ensuring node image (kindest/node:v1) 🖼  ...' >&2
echo ' ✓ Ensuring node image (kindest/node:v1) 🖼' >&2
echo ' • Preparing nodes 📦 📦   ...' >&2
echo ' ✓ Preparing nodes 📦 📦 ' >&2
echo ' • Installing CNI 🔌  ...' >&2
[ -z "${BROKEN:-}" ] || { echo "ERROR: failed to create cluster: $BROKEN" >&2; exit 1; }
"""


@pytest.fixture
def log(tmp_path, monkeypatch):
    """Reads the log, in an empty folder."""
    monkeypatch.setattr(store, "STORE", tmp_path / "store")
    monkeypatch.setattr(steps, "logged", False)
    return lambda: [line.split("  ", 1)[1] for line in (tmp_path / "store/kind.log").read_text().splitlines()]


@pytest.fixture
def impatient(monkeypatch):
    """Shows the steps almost at once."""
    monkeypatch.setattr(steps, "PATIENCE", 0.01)
    monkeypatch.setattr(steps, "EVERY", 0.01)
    monkeypatch.setattr(steps, "REDRAW", 0.01)


class Terminal(io.StringIO):
    """One on which lines can be replaced."""

    def isatty(self):
        return True


def test_every_cluster_has_its_own_line(log):
    with steps.follow() as now:
        steps.step("tea01", "Starting the machines")
        steps.step("tea02", "Starting the machines")
        steps.step("tea01", "Installing the network")
        steps.step("tea02", "Ready", ready=True)
        assert now.data()["lines"] == [
            {"name": "tea01", "text": "Installing the network", "ready": False},
            {"name": "tea02", "text": "Ready", "ready": True},
        ]


def test_the_time_counts_from_the_start():
    clock = Clock()
    now = steps.Steps(clock)
    clock.now += 161.4
    assert now.data()["seconds"] == 161 and now.text().startswith("2:41")


def test_a_start_inside_another_one_is_the_same_start(log):
    with steps.follow() as outer:
        with steps.follow():
            steps.step("tea01", "Starting the machines")
        steps.step("tasks", "0 of 2 are ready")
        assert [line["name"] for line in outer.data()["lines"]] == ["tea01", "tasks"]
    assert steps.current is None


def test_nobody_waits_outside_of_a_start(log, tmp_path, capsys):
    steps.step("tea01", "Starting the machines")
    assert capsys.readouterr().err == "" and not (tmp_path / "store").exists()


def test_what_is_quick_shows_nothing(log, capsys):
    with steps.follow():
        steps.step("tea01", "Waiting until it is ready")
    assert capsys.readouterr().err == ""


def test_without_a_terminal_there_are_whole_lines(log, impatient, capsys):
    with steps.follow():
        steps.step("tea01", "Installing the network")
        steps.step("tea02", "Ready", ready=True)
        steps.step("tasks", "0 of 2 are ready")
        time.sleep(0.1)
    first, *more, last = capsys.readouterr().err.splitlines()
    assert first == "The log is in .kubedryrun/kind.log"
    assert set(more) == {"0:00  tea01: Installing the network, tasks: 0 of 2 are ready"}
    assert last == "Ready after 0:00."


def test_a_start_that_failed_does_not_say_that_it_is_ready(log, impatient, capsys):
    with pytest.raises(Problem), steps.follow():
        steps.step("tea01", "Installing the network")
        time.sleep(0.05)
        raise Problem("The disk is full.")
    assert "Ready" not in capsys.readouterr().err


def test_on_a_terminal_the_lines_are_replaced(log, impatient, monkeypatch):
    monkeypatch.setenv("TERM", "xterm")
    monkeypatch.setattr(sys, "stderr", terminal := Terminal())
    with steps.follow():
        steps.step("tea01", "Installing the network")
        steps.step("tasks", "0 of 2 are ready")
        time.sleep(0.05)
        say("This machine is small.")
    shown = terminal.getvalue()
    assert "  tea01  Installing the network\x1b[K\n  tasks  0 of 2 are ready\x1b[K\n" in shown
    assert "\x1b[3A\r" in shown  # back to the first line, so the next text replaces all of them
    assert "\x1b[JThis machine is small.\n" in shown and shown.endswith("\x1b[JReady after 0:00.\n")


def test_a_narrow_terminal_cuts_long_lines(log):
    now = steps.Steps()
    now.lines["tea01"] = steps.Line("tea01", "Installing the network", False)
    assert all(len(line) < 20 for line in now.block(20))


def test_the_log_is_written_at_once_and_says_whose_line_it_is(log):
    with steps.follow():
        steps.step("tea01", "Starting the machines")
        assert log() == ["tea01  Starting the machines"]
        steps.step("tea02", "Starting the machines")
    with steps.follow():  # another start of the same command, for example the next scenario
        steps.step("tea03", "Starting the machines")
    assert [line.split()[0] for line in log()] == ["tea01", "tea02", "tea03"]


def test_every_command_begins_a_new_log(log, tmp_path):
    (tmp_path / "store").mkdir()
    (tmp_path / "store/kind.log").write_text("12:00:00  tea09  from yesterday\n")
    with steps.follow():
        steps.step("tea01", "Starting the machines")
    assert log() == ["tea01  Starting the machines"]


def test_a_full_disk_does_not_stop_a_start_because_of_the_log(log, monkeypatch):
    monkeypatch.setattr(store, "append", lambda *a: (_ for _ in ()).throw(OSError("no space left on device")))
    with steps.follow() as now:
        steps.step("tea01", "Starting the machines")
        assert now.lines


def test_a_note_stays_while_the_steps_go_on(log, capsys):
    steps.note("This machine is small.")
    with steps.follow() as now:
        steps.note("This machine is small.")
        assert now.data()["notes"] == ["This machine is small."]
    assert capsys.readouterr().err == "This machine is small.\n" * 2


@pytest.fixture
def kind(tmp_path, monkeypatch):
    """A fake kind, which says what the real one says."""
    (tmp_path / "bin").mkdir()
    file = tmp_path / "bin/kind"
    file.write_text(KIND)
    file.chmod(0o755)
    monkeypatch.setenv("PATH", f"{file.parent}:/usr/bin:/bin")
    monkeypatch.setenv("ASKED", str(tmp_path / "asked"))


def test_the_steps_of_kind_are_shown_and_all_it_says_is_in_the_log(log, kind, tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(hosts, "step", lambda name, text: seen.append((name, text)))
    hosts.create(Host("tea01"), ["kind"], "nodes: []")
    assert seen == [("tea01", "Starting the machines"), ("tea01", "Installing the network")]
    assert (tmp_path / "asked").read_text() == "nodes: []"
    assert log()[0] == 'tea01  Creating cluster "kubedryrun-tea01" ...' and len(log()) == 6


def test_a_cluster_that_does_not_start_gives_the_reason_and_the_log(log, kind, monkeypatch):
    monkeypatch.setenv("BROKEN", "no space left on device")
    with steps.follow(), pytest.raises(Problem, match="The disk is full") as problem:
        hosts.create(Host("tea01"), ["kind"], "")
    assert str(problem.value).endswith("The log is in .kubedryrun/kind.log")
    assert "ERROR: failed to create cluster" in log()[-1]


def test_the_login_of_a_proxy_is_neither_in_the_reason_nor_in_the_log(log, kind, way_out, monkeypatch):
    """kind shows the whole command that failed, and the command has the settings of the cluster in it."""
    way_out(HTTP_PROXY="http://me:it's secret@proxy:3128")
    shown = """'HTTP_PROXY=http://me:it'"'"'s secret@proxy:3128'"""
    monkeypatch.setenv("BROKEN", f'command "docker run -e {shown} -e {shown}" failed with error: exit status 125')
    with steps.follow(), pytest.raises(Problem, match="exit status 125") as problem:
        hosts.create(Host("tea01"), ["kind"], "")
    for text in (str(problem.value), log()[-1]):
        assert text.count("http://...@proxy:3128") == 2 and "secret" not in text
