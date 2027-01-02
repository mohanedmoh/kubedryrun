import json
import shutil

import pytest

from kubedryrun import Problem, cli, progress, reports, session, store
from kubedryrun.grade import Grade, Result
from kubedryrun.scenarios import find
from kubedryrun.session import Session


@pytest.fixture
def finish(world, clock, monkeypatch):
    """Takes a whole exam. Half of each task is right."""

    nothing = Grade([Result(False, 4, "all", "")], 4)
    half = Grade([Result(True, 2, "Water", ""), Result(False, 2, "Heat", "still cold")], 4)

    def take(seed=7, **grades):
        def grade(host, scenario, wait):
            return grades.get(scenario.name.replace("-", "_"), half) if wait else nothing  # it only waits at the end

        monkeypatch.setattr(session, "grade", grade)
        exam = Session.new("demo", seed=seed, clock=clock)
        exam.run = f"demo-20260102-1015{seed:02}"
        exam.start()
        exam.end()
        exam.grade()
        return exam

    return take


def test_a_finished_exam_is_kept_with_everything_that_its_report_needs(finish):
    exam = finish()
    found = reports.load(exam.run)
    assert (found["title"], found["score"], found["passed"], found["pass_mark"]) == ("Certified Tea Maker", "50%", True, 50)
    for task, kept in zip(exam.tasks, found["tasks"]):
        assert kept["title"] == task.scenario.title and kept["question"] == task.scenario.question
        assert kept["solution"] == task.scenario.solutions[0].read_text().strip()
        assert [check["reason"] for check in kept["checks"]] == ["", "still cold"]


def test_an_old_report_does_not_change_with_its_scenarios(finish, exams):
    exam = finish()
    before = reports.load(exam.run)
    for file in exams.glob("demo/*/*/question.md"):
        file.write_text("something else")
    finish(seed=8)  # another exam takes the place of the last one
    shutil.rmtree(exams / "demo")
    assert reports.load(exam.run) == before


def test_a_report_is_small(finish):
    """It is kept for ever, so it must not be a copy of whole scenarios."""
    exam = finish()
    assert (store.STORE / f"reports/{exam.run}.json").stat().st_size < 10_000


@pytest.mark.parametrize("name", ["", ".", "..", "../results", "../exam/state", "/etc/passwd", "demo-20260102-101508", "*"])
def test_only_a_known_report_is_opened(finish, name):
    finish()
    assert reports.load(name) is None


def test_a_report_that_cannot_be_read_says_so(finish):
    exam = finish()
    (store.STORE / f"reports/{exam.run}.json").write_text('{"v": 1, "ti')
    with pytest.raises(Problem, match="cannot be read"):
        reports.load(exam.run)


def test_earlier_exams_are_listed_with_the_last_one_first(finish):
    finish(seed=7)
    finish(seed=8)
    later, earlier = progress.taken()
    assert (earlier.run, later.run) == ("demo-20260102-101507", "demo-20260102-101508")
    assert (earlier.exam, earlier.text, earlier.passed) == ("demo", "50%", True)
    assert f"{earlier.time:%Y-%m-%d %H:%M:%S}" == "2026-01-02 10:15:07"


def test_an_exam_from_before_there_were_reports_still_has_its_score(world):
    store.append("results.jsonl", '{"v": 1, "type": "exam", "run": "green-tea-20250101-080000", "score": 49.9, "pass_mark": 50, "not_graded": 0}')
    (found,) = progress.taken()
    assert (found.exam, found.text, found.passed) == ("green-tea", "49%", False)


def test_without_all_grades_the_result_may_be_open(finish, world):
    exam = finish(boil_water=Grade([], 4, "tea01 does not answer"), pour_water=Grade([], 4, "tea01 does not answer"))
    exam.keep()
    (found,) = progress.taken()
    assert found.passed is exam.score().passed is None and found.text == exam.score().text
    # A line from before did not say what the score could have been
    line = {"v": 1, "type": "exam", "run": "demo-20250101-080000", "score": 30.0, "pass_mark": 50, "not_graded": 1}
    store.append("results.jsonl", json.dumps(line))
    assert progress.taken()[0].text == "30 to 100%" and progress.taken()[0].passed is None


def test_a_line_without_a_date_is_skipped(world, capsys):
    store.append("results.jsonl", '{"v": 1, "type": "exam", "run": "demo", "score": 30.0, "pass_mark": 50, "not_graded": 0}')
    assert progress.taken() == [] and "results.jsonl:1 cannot be read and is skipped" in capsys.readouterr().err


# --- clearing the history ---


def test_clearing_removes_results_reports_and_the_last_exam(finish):
    exam = finish()
    session.clear()
    assert progress.taken() == [] and progress.attempts() == {}
    assert reports.load(exam.run) is None and session.load() is None
    session.clear()  # there is nothing left, and that is fine


def test_clearing_never_touches_an_unfinished_exam(finish, clock):
    earlier = finish()
    exam = Session.new("demo", seed=8, clock=clock)
    exam.start()
    session.clear()
    assert reports.load(earlier.run) is None
    assert session.load().run == exam.run and session.load().tasks[0].scenario.question
    (store.STORE / "exam/state.json").write_text("{")  # nobody knows what is in it
    session.clear()
    assert (store.STORE / "exam/state.json").exists()
