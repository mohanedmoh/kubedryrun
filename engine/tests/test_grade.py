import subprocess
from dataclasses import replace

import pytest

from kubedryrun import grade as grading
from kubedryrun.grade import Grade, grade
from kubedryrun.hosts import Done
from kubedryrun.scenarios import find


class LocalHost:
    """Runs check.sh in the engine's own Bash, so no cluster is needed."""

    name = "tea01"

    def __init__(self, answers=(True, True)):
        self.answers = iter(answers)

    def run(self, script, namespace=None, timeout=60, env=None):
        if "readyz" in script:
            return Done(0 if next(self.answers) else 1, "", "")
        done = subprocess.run(["bash", "-c", script], capture_output=True, text=True, env={"PATH": "/usr/bin:/bin", **(env or {})})
        return Done(done.returncode, done.stdout, done.stderr)


@pytest.fixture
def boil(exams):
    def with_checks(text):
        (exams / "demo/kettle/boil-water/check.sh").write_text(text)
        return find("boil-water", exams)

    return with_checks


def test_points_are_counted_per_check(boil):
    result = grade(LocalHost(), boil('check 1 "Fills" true\ncheck 3 "Boils" false\n'), wait=0)
    assert (result.points, result.total, result.full, result.problem) == (1, 4, False, "")
    assert [r.passed for r in result.results] == [True, False]


@pytest.mark.parametrize("answers", [(False, True), (True, False)])
def test_a_cluster_that_does_not_answer_gives_no_score(boil, answers):
    result = grade(LocalHost(answers), boil('check 4 "Boils" false\n'), wait=0)
    assert result == Grade([], 4, "tea01 does not answer")


def test_in_a_cluster_of_its_own_the_api_server_may_be_what_is_broken(boil):
    scenario = replace(boil('check 1 "Fills" true\ncheck 3 "Boils" false\n'), own_cluster=True)
    result = grade(LocalHost(answers=()), scenario, wait=0)
    assert (result.points, result.problem) == (1, "")


def test_without_its_machine_even_that_has_no_score(boil):
    class Gone:
        name = "tea03"

        def run(self, script, **options):
            return Done(1, "", "No such container")

    scenario = replace(boil('check 4 "Boils" false\n'), own_cluster=True)
    assert grade(Gone(), scenario, wait=0) == Grade([], 4, "tea03 does not answer")


def test_a_check_script_that_stops_early_gives_no_score(boil):
    result = grade(LocalHost(), boil('check 1 "Fills" true\nexit 0\ncheck 3 "Boils" true\n'), wait=0)
    assert result.problem == "check.sh stopped after 1 of 2 checks"
    assert result.results == []


def test_the_script_has_time_for_every_check(boil):
    """Each check may take its full limit, and the last one starts within the waiting time."""
    assert grading.time_limit(boil('check 1 "a" true\nWITHIN=60 check 3 "b" true\n'), wait=10) >= 60 + 10 + 2 * 10
