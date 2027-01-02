"""Grades a scenario on a host."""

import base64
import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from . import ROOT, Problem, proxy
from .hosts import Host
from .scenarios import Check, Scenario

LIMIT = 20  # seconds that one attempt of a check may take. On a busy machine, every kubectl needs one or two


@dataclass(frozen=True)
class Result:
    passed: bool
    points: int
    title: str
    reason: str  # why it failed


@dataclass(frozen=True)
class Grade:
    results: list[Result]
    total: int
    problem: str = ""  # why there is no score. That is never the same as 0 points

    @property
    def points(self) -> int:
        return sum(result.points for result in self.results if result.passed)

    @property
    def full(self) -> bool:
        return not self.problem and self.points == self.total


def grade(host: Host, scenario: Scenario, wait: int = 10) -> Grade:
    """Runs the checks. They may wait `wait` seconds together until they are true; with 0 each is tried once."""
    text = (ROOT / "engine/checks.sh").read_text() + "\n" + (scenario.path / "check.sh").read_text()
    if not answers(host, scenario):
        return Grade([], scenario.points, f"{host.name} does not answer")
    done = host.run(
        text,
        namespace=scenario.namespace,
        timeout=time_limit(scenario, wait),
        env={"WAIT": str(wait), "LIMIT": str(LIMIT)},
    )
    if not answers(host, scenario):
        return Grade([], scenario.points, f"{host.name} does not answer")
    try:
        return Grade(read_results(done.out, scenario.checks), scenario.points)
    except Problem as problem:
        return Grade([], scenario.points, problem.text)


def grade_all(host: Host, scenarios: list[Scenario], wait: int = 10) -> list[tuple[Scenario, Grade]]:
    """Grades several tasks at the same time."""
    with ThreadPoolExecutor(8) as pool:
        return list(zip(scenarios, pool.map(lambda scenario: grade(host, scenario, wait), scenarios)))


def answers(host: Host, scenario: Scenario) -> bool:
    """In a cluster of its own, a broken API server can be the task. Then it is enough that the machine is there."""
    return host.run("true" if scenario.own_cluster else "kubectl get --raw=/readyz", timeout=10).code == 0


def time_limit(scenario: Scenario, wait: int) -> int:
    longer = re.findall(r"\bWITHIN=(\d+)", (scenario.path / "check.sh").read_text())
    return wait + sum(map(int, longer)) + len(scenario.checks) * (LIMIT + 2) + 10


def read_results(output: str, checks: list[Check]) -> list[Result]:
    """The lines that engine/checks.sh prints. Every check must have one, or there is no score."""
    results = []
    for line in output.split("\n"):
        if line.startswith("@@check\t"):
            _, state, points, title, reason = line.split("\t")
            title, reason = (base64.b64decode(text).decode(errors="replace") for text in (title, reason))
            results.append(Result(state == "passed", int(points), title, proxy.hide_login(reason)))
    if len(results) < len(checks):
        raise Problem(f"check.sh stopped after {len(results)} of {len(checks)} checks")
    if len(results) > len(checks):
        raise Problem(f"check.sh printed {len(results)} results for {len(checks)} checks")
    return results
