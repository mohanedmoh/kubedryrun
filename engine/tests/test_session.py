import json
import shutil
import threading
import time
from fractions import Fraction

import pytest

from kubedryrun import Problem, cli, exams as exams_module, progress, reset, session, steps, store
from kubedryrun.exams import load_exam
from kubedryrun.grade import Grade, Result
from kubedryrun.scenarios import find
from kubedryrun.session import Session

from fakes import Clock, FakeHost


@pytest.fixture
def running(world, clock):
    exam = Session.new("demo", seed=7, clock=clock)
    exam.start()
    return exam


def names(exam):
    return [(task.number, task.host, task.scenario.name) for task in exam.tasks]


def test_a_new_exam_prepares_its_hosts_and_then_starts_the_clock(world, clock, exams):
    exam = Session.new("demo", seed=7, clock=clock)
    assert session.load() is None  # nothing to protect yet
    exam.start()
    assert sorted(world[:2]) == [("reset", "tea01"), ("reset", "tea02")]
    assert {(host, name) for _, host, name in world[2:]} == {(host, name) for _, host, name in names(exam)}
    assert exam.state == "running" and exam.seconds_left() == 30 * 60


def test_a_start_counts_the_tasks_and_does_not_name_them(world, monkeypatch):
    monkeypatch.setattr(steps, "logged", False)
    exam = Session.new("demo", seed=7)
    with steps.follow() as now:
        exam.start()
        assert now.data()["lines"] == [{"name": "tasks", "text": "Ready", "ready": True}]
    log = (store.STORE / "kind.log").read_text()
    assert "tasks  0 of 2 are ready" in log and "tasks  2 of 2 are ready" in log
    assert not any(task.scenario.name in log for task in exam.tasks)


def test_a_broken_setup_does_not_start_an_exam(world, monkeypatch):
    monkeypatch.setattr(session, "grade", lambda host, scenario, wait: Grade([Result(True, 4, "all", "")], 4))
    with pytest.raises(Problem, match="already gives points before any work"):
        Session.new("demo", seed=7).start()
    assert session.load() is None


def test_after_a_task_that_cannot_start_no_other_one_is_begun(world, monkeypatch):
    begun = []

    def start(host, scenario):
        begun.append(scenario)
        if len(begun) == 1:
            raise Problem("An image could not be downloaded.")
        time.sleep(0.3)

    monkeypatch.setattr(session, "start", start)
    exam = Session.new("demo", seed=7)
    exam.tasks = exam.tasks * 10
    with pytest.raises(Problem, match="could not be downloaded"):
        exam.start()
    assert len(begun) < 10  # eight at a time


def test_too_few_scenarios_give_a_shorter_exam(world, exams, change):
    change("demo/exam.yaml", "tasks: 2", "tasks: 6")
    exam = Session.new("demo", seed=7)
    assert len(exam.tasks) == 3 and exam.limit == 15 * 60


def test_a_seed_ignores_what_was_tried(world, monkeypatch):
    before = names(Session.new("demo", seed=7))
    for name in ("boil-water", "serve-tea"):
        progress.save(find(name), Grade([Result(True, 4, "", "")], 4), run="r", mode="practice", seconds=1)
    assert names(Session.new("demo", seed=7)) == before
    tried = {s.scenario.name for s in Session.new("demo").tasks if s.scenario.domain == "kettle"}
    assert tried == {"pour-water"}


def test_after_a_restart_everything_is_as_before(running, clock):
    running.flag(2)
    clock.now += 100
    running.tick()
    later = Clock()
    later.now = 5.0  # another process, long after the first one stopped
    again = session.load(clock=later)
    assert names(again) == names(running)
    assert again.flags == {2} and again.seconds_left() == 30 * 60 - 100
    again.flag(2)
    assert session.load().flags == set()


def test_the_clock_belongs_to_the_open_task(running, clock):
    running.open(1)
    clock.now += 60
    running.open(2)
    clock.now += 30
    running.tick()
    assert [task.seconds for task in running.tasks] == [60, 30]


def test_at_zero_the_exam_ends_by_itself(running, clock):
    clock.now += 30 * 60 - 1
    running.tick()
    assert running.state == "running" and running.seconds_left() == 1
    clock.now += 5
    running.tick()
    assert running.state == "grading" and running.seconds_left() == 0
    assert running.used == 30 * 60 and running.tasks[0].seconds == 30 * 60
    assert session.load().state == "grading"


def test_the_time_stops_when_the_exam_ends(running, clock):
    clock.now += 60
    running.end()
    clock.now += 500
    running.tick()
    assert running.state == "grading" and running.used == 60


def test_a_change_of_the_repo_does_not_reach_a_running_exam(running, exams):
    texts = [task.scenario.question for task in running.tasks]
    for file in exams.glob("demo/*/*/question.md"):
        file.write_text("something else")
    shutil.rmtree(exams / "demo/cups")
    (exams / "demo/exam.yaml").write_text((exams / "demo/exam.yaml").read_text().replace("pass_mark: 50", "pass_mark: 90"))
    again = session.load()
    assert [task.scenario.question for task in again.tasks] == texts
    assert again.exam.pass_mark == 50 and load_exam("demo").pass_mark == 90


def test_a_cluster_that_was_replaced_is_noticed(running, monkeypatch):
    monkeypatch.setattr(session, "wake", FakeHost)
    again = session.load()
    again.connect()
    assert set(again.hosts) == {"tea01", "tea02"} and again.lost == set()

    monkeypatch.setattr(FakeHost, "identity", lambda self: "new" if self.name == "tea02" else f"id of {self.name}")
    again = session.load()
    again.connect()
    assert set(again.hosts) == {"tea01"} and again.lost == {"tea02"}
    lost = next(task.number for task in again.tasks if task.host == "tea02")
    with pytest.raises(reset.Stuck, match="tea02 is gone"):  # so the page offers to build it again
        again.reset(lost)


def test_starting_the_clusters_again_costs_no_time(running, clock, monkeypatch):
    def slow(name, broken=False):
        clock.now += 60
        return FakeHost(name)

    monkeypatch.setattr(session, "wake", slow)
    again = session.load(clock=clock)
    again.connect()
    assert again.seconds_left() == 30 * 60


@pytest.mark.parametrize("command", ["try boil-water", "test boil-water", "down"])
def test_nothing_may_wipe_an_unfinished_exam(running, command, capsys, monkeypatch):
    for name in ("ensure", "remove_all"):
        monkeypatch.setattr(f"kubedryrun.hosts.{name}", lambda *a: pytest.fail("this would wipe the exam"))
    assert cli.main(command.split()) == 1
    assert "An exam is not finished yet" in capsys.readouterr().err
    running.end()
    assert cli.main(command.split()) == 1  # its results are not saved yet
    running.keep()
    monkeypatch.setattr("kubedryrun.hosts.remove_all", lambda: ["kubedryrun-x"])
    assert command != "down" or cli.main(["down"]) == 0


def test_a_new_exam_never_replaces_an_unfinished_one(running):
    with pytest.raises(Problem, match="not finished"):
        Session.new("demo", seed=8)
    running.end()
    running.keep()
    assert Session.new("demo", seed=8).state == "new"


def test_a_state_that_cannot_be_read_is_not_thrown_away(running):
    file = store.STORE / "exam/state.json"
    file.write_text(file.read_text()[:50])
    with pytest.raises(Problem, match="cannot be read"):
        session.load()


def test_the_state_is_replaced_in_one_step(running, monkeypatch):
    """A crash while saving must leave the old state."""
    before = (store.STORE / "exam/state.json").read_text()
    monkeypatch.setattr("os.replace", lambda *a: (_ for _ in ()).throw(KeyboardInterrupt))
    with pytest.raises(KeyboardInterrupt):
        running.flag(1)
    assert json.loads((store.STORE / "exam/state.json").read_text()) == json.loads(before)


# --- grading ---


@pytest.fixture
def graded(running, monkeypatch):
    """The exam is over. The first task is solved, half of the second one is right, and both were worked on."""
    points = {running.tasks[0].scenario.name: (2, 2), running.tasks[1].scenario.name: (2, 0)}
    asked = []

    def grade(host, scenario, wait):
        asked.append(scenario.name)
        first, second = points[scenario.name]
        return Grade([Result(first > 0, 2, "a", "why a"), Result(second > 0, 2, "b", "why b")], 4)

    monkeypatch.setattr(session, "grade", grade)
    monkeypatch.setattr(session, "footprints", lambda host, scenarios: {s.name: "changed" for s in scenarios})
    running.open(1)
    running.end()
    running.asked = asked
    return running


def lines():
    return [json.loads(line) for line in (store.STORE / "results.jsonl").read_text().splitlines()]


def test_grading_saves_every_task_and_the_exam(graded, clock):
    graded.grade()
    first = graded.exam.domains[graded.tasks[0].scenario.domain].weight
    assert graded.state == "done" and graded.score().low == first + (100 - first) * Fraction(1, 2)
    *tasks, exam = lines()
    assert [(t["type"], t["mode"], t["points"], t["max"], t["attempted"]) for t in tasks] == [("task", "exam", 4, 4, True), ("task", "exam", 2, 4, True)]
    assert exam["type"] == "exam" and exam["run"] == tasks[0]["run"] and exam["pass_mark"] == 50 and exam["not_graded"] == 0
    assert exam["score"] == float(graded.score().low)
    assert progress.standing(find(graded.tasks[0].scenario.name), progress.attempts()).state == "solved"


def test_an_untouched_task_leaves_the_progress_alone(graded, monkeypatch):
    first, second = (task.scenario.name for task in graded.tasks)
    monkeypatch.setattr(session, "footprints", lambda host, scenarios: {s.name: "as it was" if s.name == second else "changed" for s in scenarios})
    graded.grade()
    assert set(progress.attempts()) == {first}
    assert [task.attempted for task in graded.tasks] == [True, False]


def test_after_a_crash_only_the_rest_is_graded(graded, monkeypatch):
    first = graded.tasks[0].scenario.name
    normal = session.grade

    def crash(host, scenario, wait):
        if scenario.name != first:
            raise KeyboardInterrupt
        return normal(host, scenario, wait)

    monkeypatch.setattr(session, "grade", crash)
    with pytest.raises(KeyboardInterrupt):
        graded.grade()
    again = session.load()
    assert again.state == "grading"
    monkeypatch.setattr(session, "grade", normal)
    again.connect()
    again.grade()
    assert sorted(graded.asked) == sorted(task.scenario.name for task in graded.tasks)
    assert again.state == "done" and len(lines()) == 3


def test_a_host_that_does_not_answer_gives_a_range_and_can_be_graded_again(graded, monkeypatch):
    normal, silent = session.grade, graded.tasks[1].scenario.name
    monkeypatch.setattr(session, "grade", lambda h, s, wait: Grade([], 4, "tea02 does not answer") if s.name == silent else normal(h, s, wait))
    graded.grade()
    assert graded.state == "grading" and graded.score().low < graded.score().high
    assert not (store.STORE / "results.jsonl").exists()
    monkeypatch.setattr(session, "grade", normal)
    graded.grade()
    assert graded.state == "done" and len(lines()) == 3


def test_the_result_can_be_kept_without_a_silent_host(graded, monkeypatch):
    normal, silent = session.grade, graded.tasks[1].scenario.name
    monkeypatch.setattr(session, "grade", lambda h, s, wait: Grade([], 4, "tea02 does not answer") if s.name == silent else normal(h, s, wait))
    graded.grade()
    graded.keep()
    assert graded.state == "done"
    task, exam = lines()
    assert task["scenario"] != silent and exam["not_graded"] == 1


def test_a_replaced_cluster_can_never_be_graded_so_nobody_waits_for_it(graded):
    graded.hosts.pop("tea02")
    graded.lost.add("tea02")
    graded.grade()
    assert graded.state == "done" and "was replaced" in graded.tasks[1].grade.problem
    assert lines()[-1]["not_graded"] == 1


def test_a_finished_exam_can_be_read_again(graded):
    graded.grade()
    again = session.load()
    assert again.state == "done" and again.score() == graded.score()
    assert again.tasks[1].grade == graded.tasks[1].grade


# --- resetting one task ---


def test_a_reset_touches_only_its_task(running, clock, monkeypatch):
    calls = []
    monkeypatch.setattr(session, "reset_scenario", lambda host, scenario, others: calls.append((host.name, scenario.name, others)) or ["Pod stray in default"])
    clock.now += 60
    assert running.reset(2) == ["Pod stray in default"]
    task = running.tasks[1]
    assert calls == [(task.host, task.scenario.name, [])]
    assert [t.resets for t in running.tasks] == [0, 1] and running.seconds_left() == 29 * 60
    assert session.load().tasks[1].resets == 1


def test_a_reset_that_gets_stuck_changes_nothing_else(running, monkeypatch):
    def stuck(host, scenario, others):
        raise reset.Stuck("Pod x cannot be removed")

    monkeypatch.setattr(session, "reset_scenario", stuck)
    with pytest.raises(reset.Stuck):
        running.reset(1)
    assert running.tasks[0].resets == 0 and running.state == "running"


@pytest.mark.parametrize("again", [lambda exam: exam.reset(2), lambda exam: exam.rebuild("tea02")])
def test_a_reset_that_fails_does_not_name_the_question(running, monkeypatch, again):
    """The name is often half of the answer."""
    scenario = running.tasks[1].scenario

    def broken(*args):
        raise Problem(f"{scenario.name}: this took longer than two minutes", scenario.path / "setup.sh")

    monkeypatch.setattr(session, "reset_scenario", broken)
    monkeypatch.setattr(session, "rebuild", lambda exam, host: host)
    monkeypatch.setattr(session, "start", broken)
    with pytest.raises(Problem, match="^task 2: this took longer than two minutes$"):
        again(running)


def test_a_new_cluster_in_the_exam_stops_the_clock(running, clock, world, monkeypatch):
    def rebuild(exam, host):
        clock.now += 100
        running.tick()
        assert running.seconds_left() == 30 * 60
        host = FakeHost(host.name)
        host.id = "a new cluster"
        return host

    monkeypatch.setattr(session, "rebuild", rebuild)
    del world[:]
    running.rebuild("tea02")
    assert world == [("start", "tea02", running.tasks[1].scenario.name)]
    assert running.seconds_left() == 30 * 60 and running.clusters["tea02"] == "a new cluster"
    assert [t.resets for t in running.tasks] == [0, 1]


def test_grading_waits_for_a_reset(running, monkeypatch):
    begun, go, order = threading.Event(), threading.Event(), []

    def slow(host, scenario, others):
        begun.set()
        go.wait(5)
        order.append("reset")
        return []

    monkeypatch.setattr(session, "reset_scenario", slow)
    thread = threading.Thread(target=running.reset, args=[1])
    thread.start()
    begun.wait(5)
    monkeypatch.setattr(session, "grade", lambda h, s, wait: order.append("grade") or Grade([Result(False, 4, "a", "")], 4))
    running.end()
    grading = threading.Thread(target=running.grade)
    grading.start()
    go.set()
    thread.join(5)
    grading.join(5)
    assert order[0] == "reset"
    assert running.state == "done"


def test_there_is_no_reset_after_the_end(running):
    running.end()
    with pytest.raises(Problem, match="The exam is over"):
        running.reset(1)


@pytest.mark.parametrize("again", [lambda exam: exam.reset(1), lambda exam: exam.rebuild("tea01")])
def test_a_reset_that_waited_until_the_end_does_nothing(running, monkeypatch, again):
    class Busy:
        """Another reset, and the time is over before it is done."""

        def __enter__(self):
            running.state = "grading"

        def __exit__(self, *error):
            pass

    for name in ("reset_scenario", "rebuild"):
        monkeypatch.setattr(session, name, lambda *a: pytest.fail("this deletes work that is not graded yet"))
    running.working = Busy()
    with pytest.raises(Problem, match="The exam is over"):
        again(running)


def test_a_surprise_while_grading_costs_one_grade_and_not_the_exam(graded, monkeypatch):
    broken = graded.tasks[0].scenario.name

    def grade(host, scenario, wait):
        if scenario.name == broken:
            raise OSError("no space left on device")
        return Grade([Result(True, 4, "all", "")], 4)

    monkeypatch.setattr(session, "grade", grade)
    graded.grade()
    assert "no space left on device" in graded.tasks[0].grade.problem and graded.tasks[1].grade.full
    assert graded.state == "grading"  # so it can be repeated


def test_a_host_that_could_not_be_built_again_can_be_tried_again(running, monkeypatch):
    def broken(exam, host):
        raise Problem("The disk is full.")

    host = running.tasks[0].host
    monkeypatch.setattr(session, "rebuild", broken)
    with pytest.raises(Problem, match="disk"):
        running.rebuild(host)
    with pytest.raises(reset.Stuck):  # so the page offers it once more
        running.reset(1)
    assert running.running


def test_results_are_only_kept_once(graded):
    graded.grade()
    count = len(lines())
    graded.keep()
    assert len(lines()) == count
