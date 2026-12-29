import pytest

from kubedryrun import Problem, cli, exams as exams_module
from kubedryrun.prove import Step


def test_without_a_command_all_commands_are_listed(capsys):
    assert cli.main([]) == 0
    out = capsys.readouterr().out
    assert cli.COMMANDS
    for name in cli.COMMANDS:
        assert f"./dryrun {name}" in out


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


def test_affected_tells_ci_what_to_test(exams, monkeypatch, capsys):
    monkeypatch.setattr(exams_module, "EXAMS", exams)
    assert cli.main(["affected", "exams/demo/kettle/boil-water/check.sh", "docs/design.md"]) == 0
    assert capsys.readouterr().out == 'engine=false\nscenarios=["boil-water"]\n'
    cli.main(["affected", "engine/kubedryrun/hosts.py"])
    assert capsys.readouterr().out == 'engine=true\nscenarios=["serve-tea", "boil-water", "pour-water"]\n'
    cli.main(["affected"])
    assert capsys.readouterr().out == "engine=false\nscenarios=[]\n"


def test_test_can_run_all_scenarios_at_once(proven, monkeypatch, capsys):
    def together(exam, host, scenarios):
        yield Step(True, "all solutions", f"{len(scenarios)} scenarios on {host}")

    monkeypatch.setattr("kubedryrun.prove.together", together)
    assert cli.main(["test", "--together"]) == 0
    assert "all solutions                   3 scenarios on tea01" in capsys.readouterr().out
