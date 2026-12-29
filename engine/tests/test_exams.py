import re

import pytest

from kubedryrun import ROOT, Problem
from kubedryrun.exams import load_exam


def test_an_exam_is_read_from_its_folder(exams):
    exam = load_exam("demo", exams)
    assert (exam.key, exam.title, exam.minutes, exam.tasks, exam.pass_mark) == ("demo", "Certified Tea Maker", 30, 2, 50)
    assert exam.hosts == ["tea01", "tea02"]
    assert exam.domains["kettle"].weight == 60
    assert exam.domains["kettle"].skills["heating"] == "Bring water to the right temperature"


def test_the_ckad_has_the_official_numbers():
    exam = load_exam("ckad")
    assert (exam.minutes, exam.tasks, exam.pass_mark) == (120, 16, 66)
    assert [d.weight for d in exam.domains.values()] == [20, 20, 15, 25, 20]
    assert sum(len(d.skills) for d in exam.domains.values()) == 24


@pytest.mark.parametrize(
    "old, new, expected",
    [
        ("weight: 60", "weight: 50", "weights of the domains add up to 90, not 100"),
        ("pass_mark: 50", "passmark: 50", r"exam.yaml:\d+: unknown key 'passmark'. Did you mean 'pass_mark'\?"),
        ("minutes: 30\n", "", "'minutes' is missing"),
        ("minutes: 30", "minutes: half an hour", r"exam.yaml:\d+: 'minutes' must be a whole number"),
        ("hosts: [tea01, tea02]", "hosts: tea01", r"exam.yaml:\d+: 'hosts' must be a list"),
        ("    weight: 40", "    wieght: 40", "domains.cups: unknown key 'wieght'"),
        ("serving:", "heating:", "'heating' is in two domains"),
        ("title: Cert", "title: [Cert", "not valid YAML"),
    ],
)
def test_a_mistake_names_the_file_and_the_key(exams, change, old, new, expected):
    change("demo/exam.yaml", old, new)
    with pytest.raises(Problem, match=expected) as problem:
        load_exam("demo", exams)
    assert "demo/exam.yaml" in str(problem.value)


def test_an_unknown_exam_lists_the_ones_there_are(exams):
    with pytest.raises(Problem, match="There is no exam 'coffee'. There is: demo"):
        load_exam("coffee", exams)


def test_the_engine_knows_no_real_exam():
    for file in (ROOT / "engine/kubedryrun").rglob("*"):
        if file.is_file():
            assert not re.search(r"\b(ckad|cka|cks)\b", file.read_text(errors="ignore"), re.I), file
