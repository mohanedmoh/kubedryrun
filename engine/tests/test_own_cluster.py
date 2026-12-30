"""A scenario that breaks its cluster gets one of its own: `own_cluster` in its meta.yaml, `own_hosts` in the exam."""

from dataclasses import replace

import pytest

from kubedryrun import Problem
from kubedryrun.exams import load_exam
from kubedryrun.lint import lint
from kubedryrun.pick import pick
from kubedryrun.scenarios import find
from test_pick import an_exam, names, some

EXAM, META = "demo/exam.yaml", "demo/kettle/boil-water/meta.yaml"


@pytest.fixture
def own(exams, change):
    """boil-water breaks its cluster, and the made-up exam has two for that."""
    change(EXAM, "hosts: [tea01, tea02]", "hosts: [tea01, tea02]\nown_cluster: with-worker\nown_hosts: [tea03, tea04]")
    change(META, "minutes: 3", "minutes: 3\nown_cluster: true")
    return exams


def broken(*args, **options):
    return [replace(scenario, own_cluster=True) for scenario in some(*args, **options)]


def test_an_exam_has_another_layout_for_its_own_hosts(own):
    exam = load_exam("demo", own)
    assert (exam.hosts, exam.own_hosts) == (["tea01", "tea02"], ["tea03", "tea04"])
    assert [exam.layout(name) for name in ("tea01", "tea03")] == ["single-node", "with-worker"]


def test_a_scenario_is_tried_on_the_first_host_of_its_kind(own):
    exam = load_exam("demo", own)
    assert exam.host_for(find("boil-water", own)) == "tea03"
    assert exam.host_for(find("serve-tea", own)) == "tea01"


def test_an_exam_may_have_no_own_hosts(exams):
    exam = load_exam("demo", exams)
    assert exam.own_hosts == [] and exam.layout("tea01") == "single-node"


@pytest.mark.parametrize(
    "old, new, expected",
    [
        ("own_cluster: with-worker\n", "", r"exam.yaml:\d+: 'own_hosts' needs a layout for them: 'own_cluster'"),
        ("own_hosts: [tea03, tea04]\n", "", r"exam.yaml:\d+: 'own_cluster' needs the names of the hosts: 'own_hosts'"),
        ("[tea03, tea04]", "[tea02, tea03]", r"exam.yaml:\d+: 'tea02' is in 'hosts' and in 'own_hosts'"),
    ],
)
def test_a_mistake_in_the_exam_is_named(own, change, old, new, expected):
    change(EXAM, old, new)
    with pytest.raises(Problem, match=expected):
        load_exam("demo", own)


def test_lint_knows_that_an_exam_has_no_clusters_for_it(exams, change):
    change(META, "minutes: 3", "minutes: 3\nown_cluster: true")
    (found,) = map(str, lint(["boil-water"], exams))
    assert found == f"{exams}/{META}:5: error: the exam 'demo' has no 'own_hosts', so it cannot give a scenario its own cluster"


def test_lint_knows_that_the_other_exam_has_none(cafe, own):
    (found,) = map(str, lint(["boil-water"], cafe))
    assert found.endswith("error: the exam 'cafe' has no 'own_hosts', so it cannot give a scenario its own cluster")


# --- picking ---


def tea(**weights):
    return replace(an_exam(**weights), own_cluster="with-worker", own_hosts=["own-one", "own-two"])


def test_every_broken_cluster_has_one_task():
    exam = tea(a=50, b=50)
    for seed in range(20):
        tasks = pick(exam, some("a", 6) + broken("b", 6), {}, seed, 8)
        hosts = {task.host for task in tasks if task.scenario.own_cluster}
        assert hosts == {"own-one", "own-two"} and len(tasks) == 8
        shared = [task.host for task in tasks if not task.scenario.own_cluster]
        assert shared == ["one", "two"] * 3


def test_an_exam_is_shorter_if_there_are_only_broken_clusters():
    assert len(pick(tea(a=100), broken("a", 5), {}, 1, 5)) == 2


def test_the_broken_ones_are_picked_like_the_others():
    exam, scenarios = tea(a=100), broken("a", 3) + some("a", 9)[3:]
    tried = {"a-task-0": "2026-01-01"}
    for seed in range(20):
        assert "a-task-0" not in names(pick(exam, scenarios, tried, seed, 6))


def test_two_broken_ones_with_the_same_skill_only_if_nothing_else_is_left():
    exam = tea(a=100)
    scenarios = broken("a", 4, skills=2)
    for seed in range(20):
        assert len({task.scenario.skills[0] for task in pick(exam, scenarios, {}, seed, 2)}) == 2


def test_with_less_room_there_are_fewer_broken_clusters():
    exam = tea(a=50, b=50)
    tasks = pick(replace(exam, own_hosts=["own-one"]), some("a", 6) + broken("b", 6), {}, 1, 8)
    assert [task.host for task in tasks if task.scenario.own_cluster] == ["own-one"]
