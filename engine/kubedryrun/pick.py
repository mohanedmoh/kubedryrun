"""Chooses the tasks of an exam."""

import hashlib
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from itertools import cycle

from .exams import Exam
from .grade import Grade
from .scenarios import Scenario


@dataclass
class Task:
    number: int
    host: str
    scenario: Scenario
    seconds: float = 0  # how long it was open
    resets: int = 0
    untouched: str = ""  # what belonged to it at the start, as a checksum
    attempted: bool | None = None  # whether that has changed; None before the end
    grade: Grade | None = None


def split(exam: Exam, count: int) -> dict[str, int]:
    """How many tasks each domain gets, as close to the official weights as whole tasks allow."""
    shares = {key: divmod(count * domain.weight, 100) for key, domain in exam.domains.items()}
    tasks = {key: whole for key, (whole, _) in shares.items()}
    by_rest = sorted(shares, key=lambda key: -shares[key][1])  # with the same rest, the first domain comes first
    for key in by_rest[: count - sum(tasks.values())]:
        tasks[key] += 1
    return tasks


def pick(exam: Exam, scenarios: list[Scenario], tried: Mapping[str, str], seed: int, count: int) -> list[Task]:
    """`tried` has the time of the last attempt by scenario. The same input always gives the same exam."""

    def dice(use: str) -> Callable[[Scenario], str]:
        return lambda scenario: hashlib.sha256(f"{seed} {use} {scenario.name}".encode()).hexdigest()

    # What was never tried comes first, then what was tried longest ago. Chance decides about the rest.
    waiting = sorted(scenarios, key=lambda s: (tried.get(s.name, ""), dice("pick")(s)))
    own = best([s for s in waiting if s.own_cluster], len(exam.own_hosts), [])
    waiting = [s for s in waiting if not s.own_cluster or s in own]
    chosen: list[Scenario] = []
    for domain, wanted in split(exam, count).items():
        chosen += best([s for s in waiting if s.domain == domain], wanted, chosen)
    # Too few scenarios in a domain: the others fill the gap
    chosen += best([s for s in waiting if s not in chosen], count - len(chosen), chosen)

    chosen.sort(key=dice("order"))
    shared, single = cycle(exam.hosts), iter(exam.own_hosts)
    return [Task(n, next(single if s.own_cluster else shared), s) for n, s in enumerate(chosen, 1)]


def best(waiting: list[Scenario], wanted: int, chosen: list[Scenario]) -> list[Scenario]:
    """The first ones, but a skill comes a second time only if nothing else is left."""
    skills = {scenario.skills[0] for scenario in chosen}
    new, again = [], []
    for scenario in waiting:
        (again if scenario.skills[0] in skills else new).append(scenario)
        skills.add(scenario.skills[0])
    return (new + again)[:wanted]
