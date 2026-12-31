import json

import pytest

from kubedryrun import cli, exams as exams_module, practice, store
from kubedryrun.grade import Grade, Result
from kubedryrun.reset import Stuck
from kubedryrun.scenarios import find


@pytest.fixture
def practise(tmp_path, monkeypatch, exams, capsys):
    """Runs "try" without a cluster: `points` are the grades one after the other, `keys` what the learner answers."""
    log = []

    class FakeHost:
        def __init__(self, name):
            self.name = name

        def shell(self):
            log.append("shell")

    def run(*args, points=(), keys="", touched=True):
        grades, answers = iter(points), iter(keys.split())

        def grade(host, scenario, wait=10):
            n = next(grades)
            if isinstance(n, str):
                return Grade([], 4, n)
            return Grade([Result(n in (1, 4), 1, "Water", "no water"), Result(n in (3, 4), 3, "Heat", "still cold")], 4)

        monkeypatch.setattr(practice, "grade", grade)
        monkeypatch.setattr(practice, "traces", lambda host, scenario: object() if touched else "nothing new")
        monkeypatch.setattr("builtins.input", lambda text="": next(answers))
        code = cli.main(["try", *args])
        out = capsys.readouterr()
        return code, out.out + out.err

    monkeypatch.setattr(store, "STORE", tmp_path / "store")
    monkeypatch.setattr(exams_module, "EXAMS", exams)
    monkeypatch.setattr(practice, "has_terminal", lambda: True)
    monkeypatch.setattr("kubedryrun.hosts.ensure", lambda exam, name: FakeHost(name))
    monkeypatch.setattr(practice, "reset_host", lambda exam, host: log.append("reset"))
    monkeypatch.setattr(practice, "start", lambda host, scenario: log.append(f"start {scenario.name}"))
    monkeypatch.setattr(practice, "leave_question", lambda host, scenario: None)
    run.log = log
    run.saved = lambda: [json.loads(line) for line in (tmp_path / "store/results.jsonl").read_text().splitlines()]
    return run


def test_a_solved_scenario_is_graded_saved_and_done(practise):
    code, out = practise("boil-water", points=[4], keys="q")
    assert code == 0
    assert practise.log == ["reset", "start boil-water", "shell"]
    assert "In the namespace `kettle`, create a ConfigMap named `water`." in out
    assert "4 of 4 points" in out and "Solved" in out
    assert [(e["points"], e["help"], e["attempted"], e["mode"]) for e in practise.saved()] == [(4, False, True, "practice")]


def test_every_lost_point_has_a_reason_and_work_can_go_on(practise):
    code, out = practise("boil-water", points=[1, 4], keys="c q")
    assert practise.log == ["reset", "start boil-water", "shell", "shell"]
    assert "still cold" in out and "no water" not in out
    assert [e["points"] for e in practise.saved()] == [1, 4]


def test_start_again_resets_and_is_counted(practise):
    practise("boil-water", points=[1, 4], keys="a q")
    assert practise.log == ["reset", "start boil-water", "shell"] * 2
    assert [e["resets"] for e in practise.saved()] == [0, 1]


def test_after_the_solution_was_shown_the_result_is_with_help(practise):
    _, out = practise("boil-water", points=[1, 4], keys="s c q")
    assert "--from-literal=temperature=100" in out
    assert [(e["points"], e["help"]) for e in practise.saved()] == [(1, False), (4, True)]


def test_the_solution_says_where_the_idea_comes_from(exams, change):
    change("demo/kettle/boil-water/meta.yaml", "minutes: 3", "minutes: 3\nbased_on: [https://example.com/tea-tasks]")
    assert practice.solution(find("boil-water", exams)).endswith("\n\nThe idea comes from:\nhttps://example.com/tea-tasks")
    assert "idea" not in practice.solution(find("pour-water", exams))


def test_leaving_without_touching_anything_is_no_attempt(practise):
    practise("boil-water", points=[0], keys="q", touched=False)
    assert [e["attempted"] for e in practise.saved()] == [False]


def test_a_cluster_that_does_not_answer_saves_nothing(practise, tmp_path):
    _, out = practise("boil-water", points=["tea01 does not answer"], keys="q")
    assert "Not graded: tea01 does not answer" in out
    assert not (tmp_path / "store/results.jsonl").exists()


def test_failed_goes_through_what_was_not_solved(practise):
    practise("boil-water", points=[1], keys="q")
    practise("pour-water", points=[4], keys="q")
    practise.log.clear()
    practise("--failed", points=[4], keys="q")
    assert [entry for entry in practise.log if entry.startswith("start")] == ["start boil-water"]
    assert practise("--failed")[1] == "Everything that you tried is solved.\n"


def test_a_skill_can_be_practised_one_scenario_after_the_other(practise, change, exams):
    change("demo/kettle/pour-water/meta.yaml", "[pouring]", "[pouring, heating]")
    practise("--skill", "heating", points=[4, 4], keys="n q")
    assert [entry for entry in practise.log if entry.startswith("start")] == ["start boil-water", "start pour-water"]


def test_an_unknown_key_asks_again(practise):
    code, _ = practise("boil-water", points=[4], keys="x q")
    assert code == 0


def test_try_needs_a_terminal_and_a_name(practise, monkeypatch):
    assert "./dryrun try <name>" in practise()[1]
    monkeypatch.setattr(practice, "has_terminal", lambda: False)
    assert "needs a terminal" in practise("boil-water")[1]


def test_reset_lists_what_belongs_to_no_task(practise, monkeypatch, capsys):
    monkeypatch.setattr("kubedryrun.reset.reset_scenario", lambda host, scenario: ["Pod stray in default"])
    monkeypatch.setattr("kubedryrun.grade.grade", lambda host, scenario, wait: Grade([Result(False, 4, "x", "y")], 4))
    assert cli.main(["reset", "boil-water"]) == 0
    out = capsys.readouterr().out
    assert "boil-water starts again" in out and "Pod stray in default" in out


def test_a_reset_that_leaves_points_is_an_error(practise, monkeypatch, capsys):
    monkeypatch.setattr("kubedryrun.reset.reset_scenario", lambda host, scenario: [])
    monkeypatch.setattr("kubedryrun.grade.grade", lambda host, scenario, wait: Grade([Result(True, 4, "Water", "")], 4))
    assert cli.main(["reset", "boil-water"]) == 1
    assert "Water" in capsys.readouterr().err


def test_a_stuck_reset_says_what_to_do(practise, monkeypatch, capsys):
    def stuck(host, scenario):
        raise Stuck("ClusterRole kettle-x cannot be removed from tea01.")

    monkeypatch.setattr("kubedryrun.reset.reset_scenario", stuck)
    assert cli.main(["reset", "boil-water"]) == 1
    assert "./dryrun try boil-water" in capsys.readouterr().err


def test_down_says_what_it_removed(monkeypatch, capsys):
    monkeypatch.setattr("kubedryrun.hosts.remove_all", lambda: ["kubedryrun-tea01-control-plane"])
    assert cli.main(["down"]) == 0
    assert "Removed kubedryrun-tea01-control-plane" in capsys.readouterr().out
    monkeypatch.setattr("kubedryrun.hosts.remove_all", lambda: [])
    cli.main(["down"])
    assert "nothing to remove" in capsys.readouterr().out
