"""What was solved so far. Kept on this machine only, in .kubedryrun/results.jsonl."""

import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import NamedTuple

from . import ROOT, say, store
from .exams import Exam, all_exams, load_exam
from .grade import Grade
from .scenarios import Scenario, counting_for
from .score import Score, Verdict

FILE = "results.jsonl"


class Standing(NamedTuple):
    state: str = "never tried"
    points: int = 0
    total: int = 0
    time: str = ""
    changed: bool = False  # the scenario is not the one that was solved any more

    def __str__(self):
        text = f"{self.state}, {self.points} of {self.total}" if self.state == "partly solved" else self.state
        return f"{text}, but changed since" if self.changed else text


@dataclass(frozen=True)
class Taken(Verdict):
    """An exam that was finished."""

    run: str
    exam: str
    time: datetime
    low: float
    high: float
    pass_mark: int


class Standings(NamedTuple):
    """Where the learner stands in an exam: each scenario that counts for it, with its last result."""

    exam: Exam
    now: list[tuple[Scenario, Standing]]

    def count(self, state: str, domain: str | None = None) -> int:
        return sum(standing.state == state and domain in (None, s.domain) for s, standing in self.now)


class Weak(NamedTuple):
    skill: str
    share: float  # of the points, in the last attempts
    scenarios: list[Scenario]


def save(scenario: Scenario, grade: Grade, *, run, mode, seconds, attempted=True, help=False, resets=0) -> None:
    line = {
        "v": 1,
        "type": "task",
        "time": f"{datetime.now(UTC):%Y-%m-%dT%H:%M:%SZ}",
        "run": run,
        "scenario": scenario.name,
        "mode": mode,
        "points": grade.points,
        "max": grade.total,
        "seconds": seconds,
        "attempted": attempted,
        "help": help,
        "resets": resets,
        "hash": fingerprint(scenario),
        "checks": ["pass" if result.passed else "fail" for result in grade.results],
    }
    store.append(FILE, json.dumps(line))


def save_exam(run: str, score: Score, not_graded: int) -> None:
    points = {"score": float(score.low), "high": float(score.high), "pass_mark": score.pass_mark}
    store.append(FILE, json.dumps({"v": 1, "type": "exam", "run": run, **points, "not_graded": not_graded}))


def fingerprint(scenario: Scenario) -> str:
    """Changes with everything that makes a task a different one. A corrected link to the docs does not."""
    total = hashlib.sha256(scenario.namespace.encode())
    for path in sorted(p for p in scenario.path.rglob("*") if p.is_file()):
        name = path.relative_to(scenario.path).as_posix()
        if name in ("question.md", "check.sh", "prepare.sh", "setup.sh", "setup.yaml") or name.startswith("files/"):
            total.update(name.encode() + path.read_bytes())
    return total.hexdigest()[:12]


def read(kind: str, take: Callable[[dict], None]) -> None:
    """Gives all lines of this type to `take`, the oldest first."""
    path = store.STORE / FILE
    for number, line in enumerate(path.read_text().splitlines() if path.is_file() else [], 1):
        try:
            entry = json.loads(line)
            if entry["type"] == kind:
                take(entry)
        except (ValueError, KeyError, TypeError):
            name = path.relative_to(ROOT) if path.is_relative_to(ROOT) else path
            say(f"{name}:{number} cannot be read and is skipped")


def attempts() -> dict[str, list[dict]]:
    """All attempts by scenario, the oldest first. Untouched tasks are left out."""
    found: dict[str, list[dict]] = {}

    def take(entry: dict) -> None:
        if entry["attempted"]:
            found.setdefault(entry["scenario"], []).append(entry)

    read("task", take)
    return found


def taken() -> list[Taken]:
    """The finished exams, the last one first."""
    found: list[Taken] = []

    def take(entry: dict) -> None:
        exam, day, hour = entry["run"].rsplit("-", 2)
        time = datetime.strptime(day + hour, "%Y%m%d%H%M%S").astimezone(UTC)
        # Older lines only say how many tasks have no grade. Then nobody knows how good it could have been
        high = entry.get("high", 100.0 if entry["not_graded"] else entry["score"])
        found.append(Taken(entry["run"], exam, time, entry["score"], high, entry["pass_mark"]))

    read("exam", take)
    return found[::-1]


def standing(scenario: Scenario, found: dict[str, list[dict]]) -> Standing:
    """The last attempt counts."""
    if scenario.name not in found:
        return Standing()
    last = found[scenario.name][-1]
    if last["points"] == last["max"]:
        state = "solved with help" if last["help"] else "solved"
    else:
        state = "partly solved" if last["points"] else "not solved"
    return Standing(state, last["points"], last["max"], last["time"], last["hash"] != fingerprint(scenario))


def unsolved(exam: Exam) -> list[Scenario]:
    """What was tried and is not solved without help."""
    found = attempts()
    everything = [s for s in counting_for(exam) if s.name in found]
    return [s for s in everything if standing(s, found).state != "solved" or standing(s, found).changed]


def overview(skill: str | None = None) -> str:
    """The scenarios of every exam by domain, each with its last result."""
    found, parts = attempts(), []
    for exam in map(load_exam, all_exams()):
        lines: list[str] = []
        scenarios = counting_for(exam)
        shown = [s for s in scenarios if not skill or skill in s.skills]
        width = max((len(s.name) for s in shown), default=0)
        titles = max((len(s.title) for s in shown), default=0)
        for domain in exam.domains.values():
            mine = [s for s in shown if s.domain == domain.key]
            covered = {name for s in scenarios for name in s.skills}
            wanted = {key: text for key, text in domain.skills.items() if key == skill or not skill}
            missing = [f"{key} ({text})" for key, text in wanted.items() if key not in covered]
            if not mine and not missing:
                continue
            lines.append(f"\n{domain.title} ({domain.weight}%)")
            lines += [f"  {s.name:<{width}}  {s.title:<{titles}}  {standing(s, found)}" for s in mine]
            lines += [f"  No scenario yet: {text}" for text in missing]
        if lines:
            title = [exam.title] if len(all_exams()) > 1 else []
            parts.append("\n".join(title + lines).strip("\n"))
    return "\n\n\n".join(parts)


def standings() -> list[Standings]:
    found = attempts()
    return [Standings(exam, [(s, standing(s, found)) for s in counting_for(exam)]) for exam in map(load_exam, all_exams())]


def weakest(now: list[tuple[Scenario, Standing]]) -> list[Weak]:
    """The skills that need practice most. Solved with help counts as nothing."""
    shares: dict[str, list[tuple[float, Scenario]]] = {}
    for s, n in now:
        if n.total and n.state != "solved":
            share = 0 if n.state == "solved with help" else n.points / n.total
            shares.setdefault(s.skills[0], []).append((share, s))
    found = [Weak(skill, sum(share for share, _ in tried) / len(tried), [s for _, s in tried]) for skill, tried in shares.items()]
    return sorted(found, key=lambda weak: (weak.share, weak.skill))[:5]


def summary() -> str:
    """How much of every exam is solved, and which skills need practice most."""
    parts = []
    states = ["solved", "partly solved", "not solved", "solved with help", "never tried"]
    for mine in standings():
        exam = mine.exam
        lines = [f"{exam.title}: {mine.count('solved')} of {len(mine.now)} scenarios solved", ""]
        width = max(len(domain.title) for domain in exam.domains.values())
        lines.append(" " * width + "".join(f"  {state}" for state in states))
        for domain in exam.domains.values():
            cells = "".join(f"  {mine.count(state, domain.key) or '-':>{len(state)}}" for state in states)
            lines.append(f"{domain.title:<{width}}{cells}")

        weak = weakest(mine.now)
        if weak:
            lines += ["", "Weakest skills, by the points of your last attempts. Solved with help counts as 0%:"]
        for skill, share, scenarios in weak:
            lines.append(f"  {skill}  {share:.0%}  ./dryrun try {' '.join(s.name for s in scenarios)}")
        parts.append("\n".join(lines))
    return "\n\n".join(parts)
