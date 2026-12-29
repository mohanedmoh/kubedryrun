import random
from dataclasses import replace
from pathlib import Path

import pytest

from kubedryrun.exams import Domain, load_exam
from kubedryrun.pick import pick, split
from kubedryrun.scenarios import Scenario

DEMO = Path(__file__).parent / "exams"


def an_exam(**weights):
    domains = {key: Domain(key, key.title(), weight, {f"{key}-{n}": "" for n in range(9)}) for key, weight in weights.items()}
    return replace(load_exam("demo", DEMO), domains=domains, hosts=["one", "two"])


def some(domain, count, skills=9):
    """Scenarios of a domain. Their first skill repeats after `skills` of them."""
    return [
        Scenario(f"{domain}-task-{n}", "demo", domain, Path(), "", [f"{domain}-{n % skills}"], f"{domain}{n}", 5, [])
        for n in range(count)
    ]


def names(tasks):
    return {task.scenario.name for task in tasks}


@pytest.mark.parametrize(
    "weights, expected",
    [
        ([20, 20, 15, 25, 20], [3, 3, 3, 4, 3]),  # CKAD
        ([10, 30, 15, 25, 20], [2, 5, 2, 4, 3]),  # CKA
        ([15, 15, 10, 20, 20, 20], [3, 2, 2, 3, 3, 3]),  # CKS: the first two have the same remainder
    ],
)
def test_the_official_weights_give_sixteen_tasks(weights, expected):
    exam = an_exam(**{f"d{n}": weight for n, weight in enumerate(weights)})
    assert list(split(exam, 16).values()) == expected


def test_tasks_are_numbered_and_alternate_between_the_hosts():
    exam = an_exam(a=50, b=50)
    tasks = pick(exam, some("a", 5) + some("b", 5), {}, seed=1, count=6)
    assert [task.number for task in tasks] == [1, 2, 3, 4, 5, 6]
    assert [task.host for task in tasks] == ["one", "two"] * 3
    assert [t.scenario.domain for t in tasks].count("a") == 3


def test_the_domains_are_mixed():
    exam = an_exam(a=50, b=50)
    orders = {tuple(t.scenario.domain for t in pick(exam, some("a", 5) + some("b", 5), {}, seed, 6)) for seed in range(20)}
    assert len(orders) > 5


def test_a_seed_always_gives_the_same_exam():
    exam, scenarios = an_exam(a=50, b=50), some("a", 9) + some("b", 9)
    first = pick(exam, scenarios, {}, seed=7, count=6)
    assert pick(exam, scenarios[::-1], {}, seed=7, count=6) == first
    assert any(pick(exam, scenarios, {}, seed, 6) != first for seed in range(5))


def test_never_tried_comes_first_and_then_what_was_tried_longest_ago():
    exam, scenarios = an_exam(a=100), some("a", 4)
    tried = {"a-task-0": "2026-03-01", "a-task-1": "2026-01-01", "a-task-2": "2026-02-01"}
    for seed in range(20):
        assert names(pick(exam, scenarios, tried, seed, 1)) == {"a-task-3"}
        assert names(pick(exam, scenarios, tried, seed, 3)) == {"a-task-3", "a-task-1", "a-task-2"}


def test_a_skill_comes_twice_only_if_nothing_else_is_left():
    exam, scenarios = an_exam(a=100), some("a", 6, skills=3)
    for seed in range(20):
        assert len({t.scenario.skills[0] for t in pick(exam, scenarios, {}, seed, 3)}) == 3
        assert len(pick(exam, scenarios, {}, seed, 5)) == 5


def test_a_domain_with_too_few_scenarios_is_filled_from_the_others():
    exam = an_exam(a=50, b=50)
    tasks = pick(exam, some("a", 1) + some("b", 9), {}, seed=3, count=6)
    assert [t.scenario.domain for t in tasks].count("a") == 1 and len(tasks) == 6


def test_there_are_never_more_tasks_than_scenarios():
    assert len(pick(an_exam(a=50, b=50), some("a", 2) + some("b", 1), {}, seed=3, count=16)) == 3


def test_one_new_scenario_changes_at_most_one_task():
    exam = an_exam(a=20, b=20, c=15, d=25, e=20)
    chance = random.Random(1)
    for seed in range(1000):
        scenarios = [s for key in exam.domains for s in some(key, chance.randint(1, 6), skills=4)]
        new = replace(some(chance.choice("abcde"), 1)[0], name="new")
        new = replace(new, skills=[f"{new.domain}-{chance.randint(0, 3)}"])
        before, after = names(pick(exam, scenarios, {}, seed, 16)), names(pick(exam, [*scenarios, new], {}, seed, 16))
        assert len(before - after) <= 1 and len(after - before) <= 1
