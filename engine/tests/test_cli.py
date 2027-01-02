import re

import pytest

from kubedryrun import ROOT, Problem, cli, exams as exams_module
from kubedryrun.prove import Step


def test_without_a_command_all_commands_are_listed(capsys):
    assert cli.main([]) == 0
    out = capsys.readouterr().out
    assert cli.COMMANDS
    for name in cli.COMMANDS:
        assert f"./dryrun {name}" in out


def test_the_readme_lists_the_commands_as_they_are():
    shown = re.search(r"## Commands\n\n```\n(.*?)```", (ROOT / "README.md").read_text(), re.S)[1].splitlines()
    rows = {re.sub(" +", " ", row) for row in cli.overview().splitlines()}
    for_learners = {row for row in rows if not row.startswith(("./dryrun affected", "./dryrun images", "./dryrun unit"))}
    assert {re.sub(" +", " ", row) for row in shown} == for_learners


def test_a_typo_suggests_the_closest_command(capsys):
    assert cli.main(["unti"]) == 2
    assert "Did you mean 'unit'?" in capsys.readouterr().err


def test_a_problem_is_one_sentence_and_not_a_traceback(capsys, monkeypatch):
    def broken(args):
        raise Problem("The file is not there.")

    monkeypatch.setitem(cli.COMMANDS, "broken", cli.Command([("broken", "")], broken))
    assert cli.main(["broken"]) == 1
    assert capsys.readouterr().err == "The file is not there.\n"


def test_ctrl_c_ends_quietly(capsys, monkeypatch):
    def interrupted(args):
        raise KeyboardInterrupt

    monkeypatch.setitem(cli.COMMANDS, "long", cli.Command([("long", "")], interrupted))
    assert cli.main(["long"]) == 130
    assert "Traceback" not in capsys.readouterr().err


@pytest.fixture
def proven(exams, monkeypatch):
    """Runs "test" on the made-up exam without a cluster. Each scenario gives the steps that a test chose."""
    steps = {}

    def prove(exam, host, scenario):
        for step in steps.get(scenario.name, [Step(True, "solution.sh", "4 of 4 points")]):
            if isinstance(step, Problem):
                raise step
            yield step

    monkeypatch.setattr(exams_module, "EXAMS", exams)
    monkeypatch.setattr("kubedryrun.hosts.ensure", lambda exam, name: name)
    monkeypatch.setattr("kubedryrun.prove.prove", prove)
    return steps


def test_test_prints_every_step(proven, capsys):
    assert cli.main(["test", "boil-water"]) == 0
    assert capsys.readouterr().out == "boil-water\n  ok    solution.sh                     4 of 4 points\n\n1 scenario, all proven\n"


def test_test_goes_through_all_scenarios_and_fails_if_one_does(proven, capsys):
    proven["pour-water"] = [Step(False, "solution.sh", "0 of 4 points\nThe water: too cold")]
    proven["serve-tea"] = [Problem("does not start")]
    assert cli.main(["test"]) == 1
    out = capsys.readouterr().out
    assert "  FAIL  solution.sh                     0 of 4 points\n" + " " * 40 + "The water: too cold\n" in out
    assert "  FAIL  setup                           does not start\n" in out
    assert out.endswith("\n3 scenarios, 2 not proven: serve-tea, pour-water\n")


def test_test_needs_no_cluster_to_find_simple_mistakes(proven, exams, capsys, monkeypatch):
    monkeypatch.setattr("kubedryrun.hosts.ensure", lambda exam, name: pytest.fail("no cluster is needed for this"))
    (exams / "demo/kettle/boil-water/solution.sh").write_text("sleep 5\n")
    assert cli.main(["test", "boil-water"]) == 1
    assert "solution.sh:1: error: no 'sleep'" in capsys.readouterr().out


@pytest.mark.parametrize(
    "words",
    ["list --skill=heat", "list boil-water", "progress now", "down boil-water", "reset boil-water serve-tea",
     "new demo/kettle/a demo/kettle/b", "try boil-water --skil heat", "test --togehter", "lint --all"],
)  # fmt: skip
def test_what_a_command_does_not_know_is_refused(words, proven, capsys, monkeypatch):
    monkeypatch.setattr("kubedryrun.hosts.remove_all", lambda: pytest.fail("nothing may be removed"))
    monkeypatch.setattr("kubedryrun.practice.practise", lambda _: pytest.fail("nothing may start"))
    name, *args = words.split()
    assert cli.main([name, *args]) == 1
    err = capsys.readouterr().err
    unknown = next(a for a in reversed(args) if a not in ("heat",))
    assert unknown in err and f"./dryrun {name}" in err


@pytest.fixture
def served(world, monkeypatch):
    """Does not open a page, but keeps what it would show."""
    pages = []
    monkeypatch.setattr("kubedryrun.web.open_terminal", lambda hosts: "http://localhost:1/x/")
    monkeypatch.setattr("kubedryrun.web.serve", pages.append)
    return pages


def test_exam_starts_one_and_goes_on_with_it(served, capsys):
    assert cli.main(["exam", "--seed", "7"]) == 0
    first = served[0].session
    assert first.state == "running" and first.seed == 7
    first.flag(2)
    assert cli.main(["exam"]) == 0
    assert served[1].session.run == first.run and served[1].session.flags == {2}
    assert "Going on with your exam" in capsys.readouterr().err


def test_a_seed_does_not_replace_a_running_exam(served, capsys):
    cli.main(["exam"])
    assert cli.main(["exam", "--seed", "8"]) == 1
    assert "An exam is not finished yet" in capsys.readouterr().err and len(served) == 1


def test_an_exam_can_be_thrown_away(served, capsys, monkeypatch):
    cli.main(["exam"])
    assert cli.main(["exam", "--discard"]) == 0
    assert "thrown away" in capsys.readouterr().out
    assert cli.main(["exam", "--discard"]) == 0
    assert "no unfinished exam" in capsys.readouterr().out
    assert cli.main(["exam", "--seed", "8"]) == 0 and served[-1].session.seed == 8


@pytest.mark.parametrize("words", ["exam ckda", "exam --seed x", "exam demo again", "exam --sed 7"])
def test_exam_refuses_what_it_does_not_know(served, words, capsys):
    assert cli.main(words.split()) == 1
    assert capsys.readouterr().err and not served


def test_try_can_use_the_page(served, monkeypatch):
    class Practice:
        def __init__(self, scenario):
            self.scenario, self.host = scenario, None

    monkeypatch.setattr("kubedryrun.web.Practice", Practice)
    assert cli.main(["try", "boil-water", "--browser"]) == 0
    assert served[0].practice.scenario.name == "boil-water" and served[0].session is None


def test_the_page_practises_one_question_at_a_time(served, capsys):
    assert cli.main(["try", "--browser", "boil-water", "pour-water"]) == 1
    assert "one question" in capsys.readouterr().err


def test_reset_during_an_exam_goes_through_the_page(served, monkeypatch, capsys):
    cli.main(["exam", "--seed", "7"])
    session = served[0].session
    pressed = []
    monkeypatch.setattr("kubedryrun.web.press", lambda path: pressed.append(path) or {"strays": ["Pod x in default"]})
    monkeypatch.setattr("kubedryrun.hosts.ensure", lambda *a: pytest.fail("this could wipe the exam"))
    assert cli.main(["reset", session.tasks[1].scenario.name]) == 0
    assert cli.main(["reset", "1"]) == 0
    assert pressed == ["/reset/2", "/reset/1"] and "Pod x in default" in capsys.readouterr().out
    assert cli.main(["reset", "3"]) == 1
    assert "not in your exam" in capsys.readouterr().err


def test_reset_needs_the_page_of_a_running_exam(served, capsys, monkeypatch, tmp_path):
    cli.main(["exam"])
    monkeypatch.setattr("kubedryrun.web.KEY", tmp_path / "key")
    assert cli.main(["reset", "1"]) == 1
    assert "Go on with it first: ./dryrun exam" in capsys.readouterr().err


def test_affected_tells_ci_what_to_test(exams, monkeypatch, capsys):
    monkeypatch.setattr(exams_module, "EXAMS", exams)
    assert cli.main(["affected", "exams/demo/kettle/boil-water/check.sh", "docs/design.md"]) == 0
    assert capsys.readouterr().out == 'engine=false\nscenarios=["boil-water"]\n'
    cli.main(["affected", "engine/kubedryrun/hosts.py"])
    assert capsys.readouterr().out == 'engine=true\nscenarios=["serve-tea boil-water pour-water"]\n'
    cli.main(["affected"])
    assert capsys.readouterr().out == "engine=false\nscenarios=[]\n"


def test_test_can_run_all_scenarios_at_once(proven, monkeypatch, capsys):
    def together(exam, host, scenarios):
        yield Step(True, "all solutions", f"{len(scenarios)} scenarios on {host}")

    monkeypatch.setattr("kubedryrun.prove.together", together)
    assert cli.main(["test", "--together"]) == 0
    assert "all solutions                   3 scenarios on tea01" in capsys.readouterr().out


def test_images_prepares_all_of_them(way_out, monkeypatch, exams, capsys):
    monkeypatch.setattr(exams_module, "EXAMS", exams)
    for user in ("hosts", "terminal"):
        monkeypatch.setattr(f"kubedryrun.{user}.build", lambda name, settings, use: f"kubedryrun-{name}:1")
    assert cli.main(["images"]) == 0
    assert capsys.readouterr().out.split() == ["kubedryrun-node:1", "kubedryrun-base:1"]
