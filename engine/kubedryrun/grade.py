"""Grades a scenario on a host."""

import base64
from dataclasses import dataclass

from . import Problem
from .scenarios import Check


@dataclass(frozen=True)
class Result:
    passed: bool
    points: int
    title: str
    reason: str  # why it failed


def read_results(output: str, checks: list[Check]) -> list[Result]:
    """The lines that engine/checks.sh prints. Every check must have one, or there is no score."""
    results = []
    for line in output.split("\n"):
        if line.startswith("@@check\t"):
            _, state, points, title, reason = line.split("\t")
            title, reason = (base64.b64decode(text).decode(errors="replace") for text in (title, reason))
            results.append(Result(state == "passed", int(points), title, reason))
    if len(results) < len(checks):
        raise Problem(f"check.sh stopped after {len(results)} of {len(checks)} checks")
    if len(results) > len(checks):
        raise Problem(f"check.sh printed {len(results)} results for {len(checks)} checks")
    return results
