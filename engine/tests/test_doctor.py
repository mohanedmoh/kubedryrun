import json
import threading
import time
from urllib.error import URLError

import pytest

from kubedryrun import Problem, cli, doctor, hosts, session
from kubedryrun.exams import load_exam


def machine(states=(), memory=8000, total=8000, disk=50_000, inotify=1000, image=True):
    return doctor.Machine(dict(states), memory, total, disk, inotify, image, mac=False)


@pytest.fixture
def broken(exams, change):
    """The made-up exam with two tasks that break their cluster."""
    change("demo/exam.yaml", "hosts: [tea01, tea02]", "hosts: [tea01]\nown_cluster: with-worker\nown_hosts: [tea02, tea03]")
    return load_exam("demo", exams)


def test_an_exam_needs_what_its_hosts_need(broken):
    assert doctor.needs(broken, machine(image=False), own=2) == (1300 + 2 * 900, 1300 + 1600 + 2 * 2400, 64 + 2 * 96)
    assert doctor.needs(broken, machine(), own=0) == (1300, 1600, 64)


def test_a_cluster_that_is_there_needs_less(broken):
    there = machine({"tea01": "running", "tea02": "exited"})
    assert doctor.needs(broken, there, own=2) == (2 * 900, 2400, 2 * 96)


def test_a_big_machine_is_enough_for_the_exam(broken):
    check = doctor.exam_room(broken, machine())
    assert (check.level, check.name, check.advice) == ("ok", "DEMO exam", "")


def test_with_less_memory_an_exam_has_fewer_tasks_about_a_broken_cluster(broken):
    check = doctor.exam_room(broken, machine(memory=2500))
    assert check.level == "warn" and "1 of 2" in check.text and "memory" in check.advice


@pytest.mark.parametrize(
    "short, word",
    [({"memory": 1200}, "memory"), ({"disk": 1000}, "disk"), ({"inotify": 20}, "inotify")],
)
def test_what_is_missing_for_an_exam_is_said(broken, short, word):
    check = doctor.exam_room(broken, machine(**short))
    assert check.level == "warn" and word in check.text + check.advice


def test_a_machine_that_is_too_small_for_an_exam_is_told_so(broken):
    check = doctor.exam_room(broken, machine(memory=1000, total=1100))
    assert "Docker has only" in check.text


@pytest.mark.parametrize("short", [{"memory": 500}, {"disk": 1500}, {"inotify": 30}])
def test_not_even_one_question_is_a_failure(broken, short):
    assert doctor.one_question([broken], machine(**short)).level == "FAIL"
    assert doctor.one_question([broken], machine()).level == "ok"


def test_one_question_needs_nothing_new_on_a_running_cluster(broken):
    assert doctor.one_question([broken], machine({"tea01": "running"}, memory=100, disk=100, inotify=0)).level == "ok"


INFO = {
    "ServerVersion": "29.1.0",
    "OperatingSystem": "Docker Desktop",
    "SecurityOptions": ["name=seccomp,profile=builtin", "name=cgroupns"],
    "CgroupVersion": "2",
    "Architecture": "aarch64",
    "NCPU": 8,
    "MemTotal": 8_000_000_000,
    "Name": "secret-machine",
    "DockerRootDir": "/home/somebody/.local/share/docker",
    "HttpProxy": "http://somebody:password@proxy:3128",
}


def test_docker_is_described_without_names_of_people_or_machines():
    found = doctor.docker_checks(INFO, "29.0.0")
    assert {check.level for check in found} == {"ok"}
    text = doctor.render([("Docker", found)])
    assert "client 29.0.0, server 29.1.0, Docker Desktop" in text and "not rootless" in text and "cgroup v2" in text
    assert "somebody" not in text and "secret" not in text and "proxy" not in text


@pytest.mark.parametrize(
    "change, level, word",
    [
        ({"CgroupVersion": "1"}, "FAIL", "cgroup v2"),
        ({"Architecture": "riscv64"}, "FAIL", "Intel"),
        ({"NCPU": 1}, "warn", "2 CPUs"),
    ],
)
def test_what_docker_cannot_do_is_said(change, level, word):
    (check,) = [check for check in doctor.docker_checks(INFO | change, "29") if check.level != "ok"]
    assert check.level == level and word in check.advice


def test_only_our_containers_are_shown():
    containers = {
        "kubedryrun-tea01-control-plane": "running",
        "kubedryrun-tea02-control-plane": "running",
        "kubedryrun-tea02-worker": "exited",
        "kubedryrun-tea03-control-plane": "exited",
        "kubedryrun-somebody-control-plane": "running",
        "kubedryrun-engine": "running",
        "kubedryrun-base": "running",
    }
    found = doctor.clusters(containers, ["tea01", "tea02", "tea03"])
    assert [(c.level, c.name, c.text) for c in found] == [
        ("ok", "Cluster tea01", "running"),
        ("warn", "Cluster tea02", "exited, running"),
        ("ok", "Cluster tea03", "stopped, it starts again when it is needed"),
        ("ok", "kubedryrun", "a command is running at the moment"),
        ("ok", "Other", "1 more container whose name starts with kubedryrun-"),
    ]
    states = {"tea01": "running", "tea02": "exited", "tea03": "exited", "somebody": "running"}
    assert doctor.host_states(containers) == states
    assert doctor.clusters({}, [])[0].text == "none"


def test_an_unfinished_exam_is_shown_and_not_touched(world, exams):
    assert doctor.unfinished().text == "none"
    exam = session.Session.new("demo", 7)
    exam.start()
    before = sorted((p, p.stat().st_mtime_ns) for p in (session.store.STORE).rglob("*"))
    check = doctor.unfinished()
    assert check.level == "ok" and "DEMO" in check.text and "2 tasks" in check.text and "30 minutes left" in check.text
    assert sorted((p, p.stat().st_mtime_ns) for p in (session.store.STORE).rglob("*")) == before


def test_an_exam_that_cannot_be_read_is_a_warning_without_paths(monkeypatch):
    def broken():
        raise Problem("/home/somebody/x cannot be read")

    monkeypatch.setattr("kubedryrun.session.load", broken)
    check = doctor.unfinished()
    assert check.level == "warn" and "somebody" not in check.text + check.advice and "--discard" in check.advice


def test_the_network_is_asked_at_the_same_time_and_never_hangs():
    stuck = threading.Event()

    def reach(url):
        if "slow" in url:
            stuck.wait(30)
        return "no answer" if "gone" in url else None

    sites = [doctor.Site(name, f"https://{name}/", "for tea") for name in ("a.io", "slow.io", "gone.io")]
    began = time.monotonic()
    found = doctor.network(sites, reach, patience=0.3)
    stuck.set()
    assert time.monotonic() - began < 5
    wanted = [("ok", "answers"), ("warn", "no answer in time, for tea"), ("warn", "no answer, for tea")]
    assert [(c.level, c.text) for c in found] == wanted


def test_a_proxy_that_wants_a_password_is_named(monkeypatch):
    def ask(url, timeout):
        raise URLError(OSError("Tunnel connection failed: 407 Proxy Authentication Required"))

    monkeypatch.setattr(doctor, "urlopen", ask)
    assert doctor.reach("https://a.io/") == "the proxy asks for a password"


def test_without_docker_hub_and_its_mirror_there_are_no_images():
    found = doctor.network(doctor.sites("ghcr.io/somebody"), lambda url: "no answer")
    assert [c.name for c in found][:3] == ["ghcr.io", "registry-1.docker.io", "mirror.gcr.io"]
    assert found[-1].level == "FAIL" and "somebody" not in doctor.render([("Network", found)])
    without_mirror = doctor.network(doctor.sites("ghcr.io/x"), lambda url: "x" if "mirror" in url else None)
    assert "FAIL" not in [c.level for c in without_mirror]


def test_the_report_counts_what_is_wrong():
    checks = [doctor.Check("ok", "a", "fine"), doctor.Check("warn", "b", "low", "Do this:\n  that")]
    assert doctor.render([("Part", checks)]) == (
        "kubedryrun doctor\n\nPart\n  ok    a                     fine\n"
        "  warn  b                     low\n        Do this:\n          that\n\n1 warning\n"
    )
    twice = [checks[1], checks[1]._replace(name="c")]
    assert doctor.render([("Part", twice)]).count("Do this") == 1
    assert doctor.render([("Part", checks[:1])]).endswith("\n\nEverything is fine.\n")


@pytest.fixture
def docker(monkeypatch, exams, tmp_path):
    """A machine with Docker, as far as doctor can tell."""
    monkeypatch.setattr("kubedryrun.exams.EXAMS", exams)
    monkeypatch.setattr(session.store, "STORE", tmp_path / "store")
    answers = {"info": json.dumps(INFO), "ps": "kubedryrun-engine\trunning", "image": ""}

    def ask(*arguments, **options):
        assert arguments[0] in ("info", "ps", "image"), "doctor must not change anything"
        return answers[arguments[0]]

    monkeypatch.setattr(hosts, "docker", ask)
    monkeypatch.setattr(hosts, "free_memory", lambda: 8000)
    monkeypatch.setattr(hosts, "free_inotify", lambda needed: needed)
    monkeypatch.setattr(doctor, "free_disk", lambda: 100_000)
    monkeypatch.setattr(doctor, "reach", lambda url: None)
    return answers


def test_doctor_prints_the_whole_report(docker, capsys):
    assert cli.main(["doctor"]) == 0
    out = capsys.readouterr().out
    words_of_it = "Docker", "CPUs", "Memory", "Disk", "inotify", "One question", "DEMO exam", "Unfinished exam", "github.com"
    for words in words_of_it:
        assert words in out
    assert "kindest/node:v1.37.0\n" in out and out.endswith("Everything is fine.\n")


def test_doctor_goes_on_when_a_part_of_it_breaks(docker, monkeypatch, capsys):
    def broken():
        raise OSError("/home/somebody")

    monkeypatch.setattr(hosts, "free_memory", broken)
    assert cli.main(["doctor"]) == 0
    out = capsys.readouterr().out
    assert "could not be checked (OSError)" in out and "somebody" not in out and "github.com" in out


def test_doctor_fails_when_docker_does_not_answer_inside(docker, monkeypatch, capsys):
    def broken(*arguments, **options):
        raise Problem("no socket at /home/somebody")

    monkeypatch.setattr(hosts, "docker", broken)
    assert cli.main(["doctor"]) == 1
    out = capsys.readouterr().out
    assert "FAIL  Docker" in out and "somebody" not in out and "github.com" in out


def test_doctor_takes_no_arguments(docker, capsys):
    assert cli.main(["doctor", "--all"]) == 1
    assert "--all" in capsys.readouterr().err


def test_a_command_of_docker_that_hangs_is_a_problem(monkeypatch):
    def hangs(command, **options):
        raise hosts.subprocess.TimeoutExpired(command, options["timeout"])

    monkeypatch.setattr(hosts.subprocess, "run", hangs)
    with pytest.raises(Problem, match="does not answer"):
        hosts.docker("info", timeout=1)
