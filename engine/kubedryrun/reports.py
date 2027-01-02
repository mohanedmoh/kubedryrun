"""The reports of finished exams. Each has a file with everything that it shows.

Scenarios change, and so does the format of their files. An old report still shows the question and the solution of its
time, so it has the texts themselves and does not look at the scenarios.
"""

import json
from pathlib import Path
from typing import TYPE_CHECKING

from . import Problem, store
from .grade import Grade
from .pick import Task
from .progress import fingerprint

if TYPE_CHECKING:
    from .session import Session

FOLDER = "reports"


def report(session: "Session") -> dict:
    score = session.score()
    return {
        "v": 1,
        "run": session.run,
        "exam": session.exam.key,
        "title": session.exam.title,
        "pass_mark": score.pass_mark,
        "score": score.text,
        "passed": score.passed,
        "domains": [
            {"title": share.domain.title, "weight": float(share.weight), "low": float(share.low), "high": float(share.high)}
            for share in score.shares
        ],
        "missing": [domain.title for domain in score.missing],
        "tasks": [about(task) for task in session.tasks],
    }


def about(task: Task) -> dict:
    scenario = task.scenario
    grade = task.grade or Grade([], scenario.points, "the result was kept before this task had a grade")
    return {
        "number": task.number,
        "scenario": scenario.name,
        "hash": fingerprint(scenario),
        "title": scenario.title,
        "question": scenario.question,
        "solution": scenario.solutions[0].read_text().strip(),
        "docs": scenario.docs,
        "based_on": scenario.based_on,
        "minutes": scenario.minutes,
        "seconds": round(task.seconds),
        "resets": task.resets,
        **shown(grade, task.attempted),
    }


def shown(grade: Grade, attempted: bool | None) -> dict:
    checks = [{"title": r.title, "points": r.points, "passed": r.passed, "reason": r.reason} for r in grade.results]
    return {
        "points": grade.points,
        "total": grade.total,
        "full": grade.full,
        "problem": grade.problem,
        "attempted": attempted,
        "checks": checks,
    }


def keep(session: "Session") -> None:
    store.save(f"{FOLDER}/{session.run}.json", json.dumps(report(session)))


def known() -> dict[str, Path]:
    return {path.stem: path for path in (store.STORE / FOLDER).glob("*.json")}


def load(run: str) -> dict | None:
    """The name may come from a browser, so it is only looked up and never becomes a path."""
    path = known().get(run)
    try:
        return json.loads(path.read_text()) if path else None
    except ValueError:
        raise Problem("This report cannot be read", path) from None
