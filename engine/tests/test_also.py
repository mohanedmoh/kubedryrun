"""A scenario can count for more than one exam: `also` in its meta.yaml."""

import pytest

from kubedryrun import Problem, cli, exams as exams_module, practice, progress, session, store
from kubedryrun.exams import load_exam
from kubedryrun.grade import Grade, Result
from kubedryrun.lint import lint
from kubedryrun.prove import Step
from kubedryrun.scenarios import affected, counting_for, find
from kubedryrun.session import Session

META = "demo/kettle/boil-water/meta.yaml"


@pytest.fixture
def both(cafe, tmp_path, monkeypatch):
    monkeypatch.setattr(store, "STORE", tmp_path / "store")
    monkeypatch.setattr(exams_module, "EXAMS", cafe)
    return cafe


def test_it_counts_for_the_other_exam_with_its_skills_there(cafe):
    (guest,) = counting_for(load_exam("cafe", cafe))
    assert (guest.name, guest.exam, guest.domain, guest.skills) == ("boil-water", "cafe", "bar", ["steaming", "serving"])
    assert guest.path == cafe / "demo/kettle/boil-water"
    own = {s.name: s for s in counting_for(load_exam("demo", cafe))}
    assert sorted(own) == ["boil-water", "pour-water", "serve-tea"]
    assert (own["boil-water"].exam, own["boil-water"].domain, own["boil-water"].skills) == ("demo", "kettle", ["heating"])


def test_it_can_be_found_as_part_of_either_exam(cafe):
    assert find("boil-water", cafe).exam == "demo"
    assert find("boil-water", cafe, "cafe").domain == "bar"
    with pytest.raises(Problem, match="serve-tea: it does not count for the exam 'cafe'"):
        find("serve-tea", cafe, "cafe")


def test_a_mistake_in_one_scenario_does_not_break_the_other_exam(cafe, change):
    change("demo/kettle/pour-water/meta.yaml", "namespace:", "colour: red\nnamespace:")
    assert [s.name for s in counting_for(load_exam("cafe", cafe))] == ["boil-water"]


@pytest.mark.parametrize(
    "also, expected",
    [
        ("{coffee: [steaming]}", "error: there is no exam 'coffee'. Did you mean 'cafe'?"),
        ("{demo: [heating]}", "error: it is in the exam 'demo' already"),
        ("{cafe: [steeming]}", "error: 'steeming' is not a skill of the exam 'cafe'. Did you mean 'steaming'?"),
        ("{cafe: steaming}", "error: also: 'cafe' must be a list"),
        ("{cafe: []}", "error: also: 'cafe' must not be empty"),
        ("[cafe]", "error: 'also' must be a list of keys and values"),
    ],
)
def test_lint_finds_mistakes(cafe, change, also, expected):
    change(META, "{cafe: [steaming, serving]}", also)
    (found,) = (str(f).removeprefix(f"{cafe}/{META}:5: ") for f in lint(["boil-water"], cafe) or ["nothing"])
    assert found.startswith(expected)


def test_the_docs_must_be_allowed_in_every_exam(cafe, change):
    assert lint([], cafe) == []
    change("cafe/exam.yaml", "https://kubernetes.io/docs/", "https://coffee.example/")
    (found,) = lint(["boil-water"], cafe)
    assert "configmap/ is not allowed in the exam 'cafe'" in found.text


def test_an_exam_uses_it_and_can_be_read_again(both, world):
    Session.new("cafe", seed=1).start()
    exam = session.load()
    (task,) = exam.tasks
    assert (task.scenario.name, task.scenario.domain, task.host) == ("boil-water", "bar", "cafe01")
    assert task.scenario.path.is_relative_to(store.STORE)


def test_one_result_counts_for_both(both, capsys):
    progress.save(find("boil-water"), Grade([Result(True, 4, "a", "")], 4), run="r", mode="practice", seconds=1)
    assert cli.main(["list"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert [line.split()[-1] for line in lines if "boil-water" in line] == ["solved", "solved"]
    assert "Certified Coffee Maker: 1 of 1 scenarios solved" in progress.summary()


def test_the_list_says_which_exam_it_is_about(both, capsys):
    cli.main(["list"])
    out = capsys.readouterr().out
    assert out.startswith("Certified Coffee Maker\n\nBeans (40%)\n") and "\n\n\nCertified Tea Maker\n\nBoiling Water (60%)\n" in out
    cli.main(["list", "--skill", "steaming"])
    assert "Tea" not in capsys.readouterr().out


def test_try_offers_it_only_once(both):
    progress.save(find("boil-water"), Grade([Result(False, 4, "a", "")], 4), run="r", mode="practice", seconds=1)
    assert [s.name for s in practice.choose([], True, None)] == ["boil-water"]
    assert [(s.name, s.exam) for s in practice.choose([], False, "steaming")] == [("boil-water", "demo")]
    assert [s.name for s in practice.choose([], False, "serving")] == ["boil-water", "serve-tea"]


def test_test_proves_it_once_alone_and_with_every_exam_together(both, monkeypatch, capsys):
    proven = []
    monkeypatch.setattr("kubedryrun.hosts.ensure", lambda exam, name: name)
    monkeypatch.setattr("kubedryrun.prove.prove", lambda exam, host, scenario: proven.append((host, scenario.name)) or [])
    monkeypatch.setattr(
        "kubedryrun.prove.together", lambda exam, host, scenarios: proven.append((host, *(s.name for s in scenarios))) or []
    )
    assert cli.main(["test"]) == 0
    assert sorted(proven) == [("tea01", "boil-water"), ("tea01", "pour-water"), ("tea01", "serve-tea")]
    proven.clear()
    assert cli.main(["test", "--together"]) == 0
    assert sorted(proven) == [("cafe01", "boil-water"), ("tea01", "serve-tea", "boil-water", "pour-water")]
    proven.clear()
    assert cli.main(["test", "--together", "serve-tea"]) == 0
    assert proven == [("tea01", "serve-tea")]


def test_a_change_to_it_is_proven_once(cafe):
    assert [scenario.name for scenario in affected([f"exams/{META}"], cafe)] == ["boil-water"]
    assert affected(["exams/cafe/exam.yaml"], cafe) == []  # it is proven in its own exam


@pytest.fixture
def proofs(both, monkeypatch):
    """Runs "test" without a cluster, and writes down which exam, host and scenarios it was asked to prove."""
    done = []

    def prove(exam, host, scenario=None, scenarios=None):
        done.append((exam.key, host, [s.name for s in scenarios or [scenario]]))
        yield Step(True, "all solutions", "")

    monkeypatch.setattr("kubedryrun.hosts.ensure", lambda exam, name: name)
    monkeypatch.setattr("kubedryrun.prove.prove", prove)
    monkeypatch.setattr("kubedryrun.prove.together", prove)
    return done


def test_an_exam_can_be_named_to_test_all_of_its_scenarios(proofs, capsys):
    assert cli.main(["test", "cafe"]) == 0
    assert proofs == [("cafe", "cafe01", ["boil-water"])]
    proofs.clear()
    assert cli.main(["test", "--together", "demo"]) == 0
    assert proofs == [("demo", "tea01", ["serve-tea", "boil-water", "pour-water"])]
    proofs.clear()
    assert cli.main(["test", "--together", "cafe", "demo"]) == 0
    assert [key for key, *_ in proofs] == ["cafe", "demo"]
    assert capsys.readouterr().out.endswith("\n3 scenarios, all proven\n")  # one of them counts for both


def test_a_name_is_tested_together_in_every_exam_it_counts_for(proofs):
    assert cli.main(["test", "--together", "boil-water", "pour-water"]) == 0
    assert proofs == [("cafe", "cafe01", ["boil-water"]), ("demo", "tea01", ["boil-water", "pour-water"])]


def test_exams_and_names_do_not_mix(proofs, capsys):
    assert cli.main(["test", "--together", "cafe", "serve-tea"]) == 1
    assert "exams or scenarios, but not both" in capsys.readouterr().err and not proofs
