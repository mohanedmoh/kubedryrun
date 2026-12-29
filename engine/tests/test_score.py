from dataclasses import replace
from fractions import Fraction
from pathlib import Path

import pytest

from kubedryrun.exams import Domain, load_exam
from kubedryrun.score import score


def an_exam(pass_mark=66, **weights):
    domains = {key: Domain(key, key.title(), weight, {}) for key, weight in weights.items()}
    return replace(load_exam("demo", Path(__file__).parent / "exams"), domains=domains, pass_mark=pass_mark)


CKAD = {"a": 20, "b": 20, "c": 15, "d": 25, "e": 20}


def test_domains_count_by_their_weight_and_not_by_their_points():
    # The first three domains have the tasks with the most points: 38 of 50, which is 76%
    points = [("a", 15), ("b", 13), ("c", 10), ("d", 6), ("e", 6)]
    solved = {"a", "b", "c"}
    assert sum(p for d, p in points if d in solved) / sum(p for _, p in points) == 0.76
    result = score(an_exam(**CKAD), [(d, Fraction(p if d in solved else 0, p)) for d, p in points])
    assert (result.text, result.passed) == ("55%", False)


def test_inside_a_domain_every_task_counts_the_same():
    result = score(an_exam(a=100), [("a", Fraction(1)), ("a", Fraction(1, 2)), ("a", Fraction(0))])
    assert result.text == "50%"


@pytest.mark.parametrize(
    "share, text, passed",
    [
        (Fraction(66, 100), "66%", True),
        (Fraction(659, 1000), "65%", False),
        (Fraction(65999, 100000), "65%", False),
        (Fraction(1), "100%", True),
    ],
)
def test_the_pass_mark_is_exact_and_the_score_is_rounded_down(share, text, passed):
    result = score(an_exam(a=100), [("a", share)])
    assert (result.text, result.passed) == (text, passed)


def test_thirds_add_up_exactly():
    result = score(an_exam(a=100), [("a", Fraction(1, 3)), ("a", Fraction(2, 3)), ("a", Fraction(98, 100))])
    assert result.low == Fraction(66) and result.passed


def test_a_task_without_a_grade_gives_a_range():
    exam = an_exam(a=50, b=50)
    unclear = score(exam, [("a", Fraction(1)), ("b", Fraction(1, 2)), ("b", None)])
    assert (unclear.text, unclear.passed) == ("62 to 87%", None)
    clear = score(replace(exam, pass_mark=60), [("a", Fraction(1)), ("b", Fraction(1, 2)), ("b", None)])
    assert clear.passed is True
    assert score(replace(exam, pass_mark=90), [("a", Fraction(1)), ("b", Fraction(1, 2)), ("b", None)]).passed is False


def test_a_domain_without_tasks_gives_its_weight_to_the_others():
    result = score(an_exam(a=40, b=40, c=20), [("a", Fraction(1)), ("b", Fraction(0))])
    assert result.text == "50%"
    assert [(s.domain.key, s.weight) for s in result.shares] == [("a", 50), ("b", 50)]
    assert [domain.key for domain in result.missing] == ["c"]


def test_the_shares_of_the_domains_add_up_to_the_score():
    result = score(an_exam(**CKAD), [("a", Fraction(1)), ("b", Fraction(1, 3)), ("c", Fraction(0)), ("d", None), ("e", Fraction(1))])
    assert sum(s.low * s.weight for s in result.shares) == result.low
    assert sum(s.high * s.weight for s in result.shares) == result.high
