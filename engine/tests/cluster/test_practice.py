"""Practising and adding a scenario from start to end. Only the learner at the keyboard is replaced."""

import json

from kubedryrun import cli, exams as exams_module, practice, store
from kubedryrun.hosts import Host
from kubedryrun.new import new
from kubedryrun.prove import prove
from kubedryrun.scenarios import find


def test_half_of_the_work_then_all_of_it(host, exams, tmp_path, monkeypatch, capsys):
    work = iter(
        [
            "cat ~/question.md | grep -q ConfigMap; kubectl -n kettle create configmap water --from-literal=temperature=60",
            "kubectl -n kettle patch configmap water -p '{\"data\":{\"temperature\":\"100\"}}'",
        ]
    )
    keys = iter("cq")
    monkeypatch.setattr(store, "STORE", tmp_path / "store")
    monkeypatch.setattr(exams_module, "EXAMS", exams)
    monkeypatch.setattr(practice, "has_terminal", lambda: True)
    monkeypatch.setattr(Host, "shell", lambda self: self.do(next(work), user="candidate"))
    monkeypatch.setattr("builtins.input", lambda text="": next(keys))
    assert cli.main(["try", "boil-water"]) == 0
    out = capsys.readouterr().out
    assert "1 of 4 points" in out and "expected 100, found 60" in out and "Solved! 4 of 4 points" in out
    saved = [json.loads(line) for line in (tmp_path / "store/results.jsonl").read_text().splitlines()]
    assert [(e["points"], e["attempted"]) for e in saved] == [(1, True), (4, True)]


def test_a_shell_without_any_work_is_no_attempt(host, demo):
    boil = demo("boil-water")
    untouched = practice.traces(host, boil)
    assert practice.traces(host, boil) == untouched
    host.do("touch /opt/course/x")
    assert practice.traces(host, boil) != untouched


def test_a_new_scenario_is_proven_without_any_change(exam, host, exams, monkeypatch):
    monkeypatch.setattr(exams_module, "EXAMS", exams)
    new("demo/cups/wash-cups")
    assert [(step.ok, step.name, step.text.split("\n")[0]) for step in prove(exam, host, find("wash-cups"))] == [
        (True, "untouched cluster", "0 of 5 points"),
        (True, "solution.sh", "5 of 5 points"),
        (True, "wrong-forgot-to-scale.sh", "3 of 5 points"),
        (True, "cluster is clean again", ""),
    ]
