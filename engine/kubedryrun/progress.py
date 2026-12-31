"""What was solved so far. Kept on this machine only, in .kubedryrun/results.jsonl."""

import hashlib
import json
from datetime import UTC, datetime
from typing import NamedTuple

from . import ROOT, say, store
from .exams import Exam, all_exams, load_exam
from .grade import Grade
from .scenarios import Scenario, counting_for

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


def save_exam(run: str, score: float, pass_mark: int, not_graded: int) -> None:
    line = {"v": 1, "type": "exam", "run": run, "score": score, "pass_mark": pass_mark, "not_graded": not_graded}
    store.append(FILE, json.dumps(line))


def fingerprint(scenario: Scenario) -> str:
    """Changes with everything that makes a task a different one. A corrected link to the docs does not."""
    total = hashlib.sha256(scenario.namespace.encode())
    for path in sorted(p for p in scenario.path.rglob("*") if p.is_file()):
        name = path.relative_to(scenario.path).as_posix()
        if name in ("question.md", "check.sh", "prepare.sh", "setup.sh", "setup.yaml") or name.startswith("files/"):
            total.update(name.encode() + path.read_bytes())
    return total.hexdigest()[:12]


def attempts() -> dict[str, list[dict]]:
    """All attempts by scenario, the oldest first. Untouched tasks are left out."""
    path = store.STORE / FILE
    found: dict[str, list[dict]] = {}
    for number, line in enumerate(path.read_text().splitlines() if path.is_file() else [], 1):
        try:
            entry = json.loads(line)
            if entry["type"] == "task" and entry["attempted"]:
                found.setdefault(entry["scenario"], []).append(entry)
        except (ValueError, KeyError, TypeError):
            name = path.relative_to(ROOT) if path.is_relative_to(ROOT) else path
            say(f"{name}:{number} cannot be read and is skipped")
    return found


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


def summary() -> str:
    """How much of every exam is solved, and which skills need practice most."""
    found, parts = attempts(), []
    states = ["solved", "partly solved", "not solved", "solved with help", "never tried"]
    for exam in map(load_exam, all_exams()):
        scenarios = counting_for(exam)
        now = {s.name: standing(s, found) for s in scenarios}
        solved = sum(n.state == "solved" for n in now.values())
        lines = [f"{exam.title}: {solved} of {len(scenarios)} scenarios solved", ""]
        width = max(len(domain.title) for domain in exam.domains.values())
        lines.append(" " * width + "".join(f"  {state}" for state in states))
        for domain in exam.domains.values():
            mine = [now[s.name].state for s in scenarios if s.domain == domain.key]
            cells = "".join(f"  {mine.count(state) or '-':>{len(state)}}" for state in states)
            lines.append(f"{domain.title:<{width}}{cells}")

        shares: dict[str, list[tuple[float, str]]] = {}
        for s in scenarios:
            if (n := now[s.name]).total and n.state != "solved":
                share = 0 if n.state == "solved with help" else n.points / n.total
                shares.setdefault(s.skills[0], []).append((share, s.name))
        weakest = sorted((sum(share for share, _ in tried) / len(tried), skill) for skill, tried in shares.items())
        if weakest:
            lines += ["", "Weakest skills, by the points of your last attempts. Solved with help counts as 0%:"]
        for share, skill in weakest[:5]:
            names = " ".join(name for _, name in shares[skill])
            lines.append(f"  {skill}  {share:.0%}  ./dryrun try {names}")
        parts.append("\n".join(lines))
    return "\n\n".join(parts)
