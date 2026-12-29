"""A whole exam on two real clusters, without the page."""

import pytest

from kubedryrun import exams as exams_module, hosts, progress, session, store
from kubedryrun.grade import grade
from kubedryrun.session import Session


@pytest.fixture
def stored(tmp_path, monkeypatch, exams):
    monkeypatch.setattr(store, "STORE", tmp_path / "store")
    monkeypatch.setattr(exams_module, "EXAMS", exams)


def solve(exam, task):
    text = task.scenario.solutions[0].read_text()
    exam.hosts[task.host].do(f"set -e\n{text}", user="candidate", timeout=120)


def points(exam):
    return [grade(exam.hosts[task.host], task.scenario, 2).points for task in exam.tasks]


def test_an_exam_survives_a_restart_of_everything(stored, host):
    exam = Session.new("demo", seed=7)
    exam.start()
    assert {task.host for task in exam.tasks} == {"tea01", "tea02"} and points(exam) == [0, 0]
    solve(exam, exam.tasks[0])
    full = exam.tasks[0].scenario.points
    assert points(exam) == [full, 0]

    exam.tick()
    left = exam.seconds_left()
    for one in exam.hosts.values():
        hosts.docker("stop", "-t", "2", one.container)
    again = session.load()
    again.connect()
    assert abs(again.seconds_left() - left) <= 1  # the restart itself took much longer
    assert again.lost == set() and points(again) == [full, 0]


def test_the_same_work_on_the_wrong_host_gives_no_points(stored, host):
    exam = Session.new("demo", seed=7)
    exam.start()
    first, second = exam.tasks
    wrong = exam.hosts[second.host]
    wrong.do(f"kubectl create namespace {first.scenario.namespace}")
    wrong.do(f"set -e\n{first.scenario.solutions[0].read_text()}", user="candidate", timeout=120)
    assert points(exam) == [0, 0]


def test_reset_grading_and_a_host_that_does_not_answer(stored, change, host):
    change("demo/exam.yaml", "tasks: 2", "tasks: 3")
    exam = Session.new("demo", seed=7)
    exam.start()
    first, other, neighbour = exam.tasks
    assert first.host == neighbour.host != other.host
    for task in (first, neighbour):
        solve(exam, task)
    exam.hosts[first.host].do("kubectl run stray --image=busybox:1.37 -- sleep 1000")
    assert [text for text in exam.reset(1) if "stray" in text]
    assert points(exam) == [0, 0, neighbour.scenario.points]

    hosts.docker("stop", "-t", "2", exam.hosts[other.host].container)
    exam.end()
    exam.grade()
    assert exam.state == "grading" and other.grade.problem and not first.grade.problem
    assert exam.score().low < exam.score().high  # nobody knows yet what the other task is worth

    exam.connect()
    exam.grade()
    assert exam.state == "done" and exam.score().low == exam.score().high
    assert [task.grade.points for task in exam.tasks] == [0, 0, neighbour.scenario.points]
    assert [task.attempted for task in exam.tasks] == [False, False, True]
    assert progress.attempts()[neighbour.scenario.name][-1]["points"] == neighbour.scenario.points
