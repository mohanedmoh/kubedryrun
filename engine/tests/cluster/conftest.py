"""These tests need a real cluster. It is kept, so running them again is quick. ./dryrun down removes it."""

from pathlib import Path

import pytest

from kubedryrun import hosts
from kubedryrun.exams import load_exam
from kubedryrun.scenarios import find

DEMO = Path(__file__).parents[1] / "exams"


@pytest.fixture(scope="session")
def exam():
    return load_exam("demo", DEMO)


@pytest.fixture(scope="session")
def host(exam):
    return hosts.ensure(exam, "tea01")


@pytest.fixture
def demo():
    """Finds a scenario of the made-up exam."""
    return lambda name: find(name, DEMO)
