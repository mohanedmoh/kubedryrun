import json

import pytest

from kubedryrun import cli, exams as exams_module, progress, store
from kubedryrun.exams import load_exam
from kubedryrun.grade import Grade, Result
from kubedryrun.practice import choose
from kubedryrun.scenarios import find


@pytest.fixture
def results(tmp_path, monkeypatch, exams):
    """The file with the results, in an empty folder."""
    monkeypatch.setattr(store, "STORE", tmp_path / "store")
    monkeypatch.setattr(exams_module, "EXAMS", exams)
    return tmp_path / "store/results.jsonl"


def save(name, points, **more):
    """An attempt at boil-water has one check for 1 point and one for 3."""
    checks = [Result(points in (1, 4), 1, "a", ""), Result(points in (3, 4), 3, "b", "")]
    progress.save(find(name), Grade(checks, 4), **({"run": "r", "mode": "practice", "seconds": 60} | more))


def standing(name="boil-water"):
    return progress.standing(find(name), progress.attempts())


def test_the_last_attempt_counts_and_older_ones_stay(results):
    assert standing().state == "never tried"
    save("boil-water", 3)
    assert (standing().state, standing().points, standing().total) == ("partly solved", 3, 4)
    save("boil-water", 4)
    assert standing().state == "solved"
    save("boil-water", 0)
    assert standing().state == "not solved"
    assert len(results.read_text().splitlines()) == 3


def test_a_solution_that_was_looked_up_does_not_count_as_solved(results):
    save("boil-water", 4, help=True)
    assert standing().state == "solved with help"


def test_opening_a_solved_scenario_and_leaving_changes_nothing(results):
    save("boil-water", 4)
    save("boil-water", 0, attempted=False)
    assert standing().state == "solved"


def test_a_line_has_everything_that_is_needed_later(results):
    save("boil-water", 1, seconds=412, resets=1)
    line = json.loads(results.read_text())
    assert line.pop("time").endswith("Z")
    assert line.pop("hash") == progress.fingerprint(find("boil-water"))
    assert line == {
        "v": 1, "type": "task", "run": "r", "scenario": "boil-water", "mode": "practice", "points": 1, "max": 4,
        "seconds": 412, "attempted": True, "help": False, "resets": 1, "checks": ["pass", "fail"],
    }  # fmt: skip


def test_only_changes_that_matter_mark_a_scenario_as_changed(results, change):
    save("boil-water", 4)
    change("demo/kettle/boil-water/meta.yaml", "docs/concepts/configuration/configmap/", "docs/home/")
    assert not standing().changed
    change("demo/kettle/boil-water/check.sh", "100 degrees", "a rolling boil")
    assert standing().changed


def test_a_line_that_a_crash_cut_off_loses_only_itself(results, capsys):
    save("boil-water", 4)
    results.write_text(results.read_text() + '{"v":1,"type":"ta')
    save("pour-water", 4)
    assert standing("boil-water").state == standing("pour-water").state == "solved"
    assert "results.jsonl:2 cannot be read and is skipped" in capsys.readouterr().err


def test_list_shows_scenarios_by_domain_and_skills_without_one(results, exams, capsys):
    exam_file = exams / "demo/exam.yaml"
    exam_file.write_text(exam_file.read_text().replace("      serving: Serve", "      washing: Wash the cups\n      serving: Serve"))
    save("boil-water", 3)
    assert cli.main(["list"]) == 0
    out = capsys.readouterr().out
    assert out.index("Boiling Water") < out.index("boil-water") < out.index("pour-water") < out.index("Serving")
    assert "partly solved, 3 of 4" in next(line for line in out.splitlines() if "boil-water" in line)
    assert "never tried" in next(line for line in out.splitlines() if "pour-water" in line)
    assert "No scenario yet: washing (Wash the cups)" in out


def test_list_can_be_limited_to_a_skill(results, capsys):
    assert cli.main(["list", "--skill", "pouring"]) == 0
    out = capsys.readouterr().out
    assert "pour-water" in out and "boil-water" not in out
    assert cli.main(["list", "--skill", "porring"]) == 1
    assert "Did you mean 'pouring'?" in capsys.readouterr().err


def test_progress_counts_and_names_the_weakest_skills(results, capsys):
    save("boil-water", 1)
    save("pour-water", 4)
    assert cli.main(["progress"]) == 0
    out = capsys.readouterr().out
    assert "Certified Tea Maker: 1 of 3 scenarios solved" in out
    weakest = out[out.index("Weakest skills") :]
    assert "heating" in weakest and "25%" in weakest and "boil-water" in weakest
    assert "pouring" not in weakest


def test_what_was_solved_with_help_is_not_a_strong_skill(results, capsys):
    save("boil-water", 4, help=True)
    assert cli.main(["progress"]) == 0
    out = capsys.readouterr().out
    assert "heating  0%  ./dryrun try boil-water" in out and "100%" not in out


def test_progress_prints_a_command_that_works(results, exams, capsys):
    meta = exams / "demo/kettle/pour-water/meta.yaml"
    meta.write_text(meta.read_text().replace("[pouring]", "[heating]"))
    save("boil-water", 1)
    save("pour-water", 1)
    assert cli.main(["progress"]) == 0
    names = capsys.readouterr().out.split("./dryrun try ")[1].split()
    assert [s.name for s in choose(names, False, None)] == ["boil-water", "pour-water"]


def test_the_weakest_skills_come_with_their_scenarios(results):
    save("boil-water", 3)
    save("serve-tea", 1)
    (demo,) = progress.standings()
    assert demo.count("partly solved") == 2 and demo.count("partly solved", "cups") == 1
    assert [(weak.skill, weak.share, [s.name for s in weak.scenarios]) for weak in progress.weakest(demo.now)] == [
        ("serving", 0.25, ["serve-tea"]),
        ("heating", 0.75, ["boil-water"]),
    ]


def test_what_failed_is_what_was_tried_but_not_solved(results):
    save("boil-water", 1)
    save("pour-water", 4, help=True)
    exam = load_exam("demo")
    assert [s.name for s in progress.unsolved(exam)] == ["boil-water", "pour-water"]
    save("boil-water", 4)
    assert [s.name for s in progress.unsolved(exam)] == ["pour-water"]


def test_a_skill_without_a_scenario_says_so(results, exams, capsys):
    exam_file = exams / "demo/exam.yaml"
    exam_file.write_text(exam_file.read_text().replace("      serving: Serve", "      washing: Wash the cups\n      serving: Serve"))
    assert cli.main(["list", "--skill", "washing"]) == 0
    assert "No scenario yet: washing (Wash the cups)" in capsys.readouterr().out
