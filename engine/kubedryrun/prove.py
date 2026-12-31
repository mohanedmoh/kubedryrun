"""Proves on a real cluster that the checks of a scenario fail before its solution, and pass after it."""

from collections.abc import Callable, Iterator
from pathlib import Path
from typing import NamedTuple

from .exams import Exam
from .grade import Grade, grade, grade_all
from .hosts import Host
from .reset import belongs, clear_host, reset_host, reset_scenario
from .scenarios import Scenario
from .snapshot import baseline, checksums, objects
from .start import settle, start, why


# Seconds that checks may wait. A wrong answer gets as long as in a real grading, a solution on a slow machine longer.
# After a restart all of them begin again at the same time.
SOLUTION, WRONG, RESTARTED = 20, 10, 60


class Step(NamedTuple):
    ok: bool
    name: str
    text: str = ""


def prove(exam: Exam, host: Host, scenario: Scenario) -> Iterator[Step]:
    reset_host(exam, host)
    start(host, scenario)
    own = scenario.own_cluster  # it may change everything there
    yield untouched(grade(host, scenario, wait=0), "" if own else damage(host, scenario))
    answers = [*scenario.solutions, *scenario.wrong]
    for file in answers:
        if file is not answers[0]:
            if own:
                reset_host(exam, host)
            elif left := clear_host(host):
                yield Step(False, "cluster is clean again", ", ".join(left))
                return  # the next run gets a new cluster
            start(host, scenario)
        limit = 300 if own else 120
        done = host.run(f"set -e\n{file.read_text()}", user="candidate", timeout=limit)
        harm = "" if own else damage(host, scenario, strays=file in scenario.wrong)
        if harm:
            yield Step(False, file.name, harm)
        elif done.code:
            yield Step(False, file.name, f"stopped: {why(done, limit)}")
        else:
            wait = WRONG if file in scenario.wrong else SOLUTION
            yield judge(file, grade(host, scenario, wait))
        if harm and harm.startswith("changed"):
            return  # the next run gets a new cluster
    if own:
        same = reset_host(exam, host) == "clean"
        yield Step(same, "cluster works again", "" if same else "only a new one did, so a reset takes much longer")
        return
    left = clear_host(host)
    yield Step(not left, "cluster is clean again", ", ".join(left))


def together(exam: Exam, host: Host, scenarios: list[Scenario]) -> Iterator[Step]:
    """Proves that the tasks of an exam do not get in each other's way, also when one of them is reset.

    An exam can be stopped and goes on later, so the cluster starts again before the solutions and after them.
    """
    reset_host(exam, host)
    for scenario in scenarios:
        start(host, scenario)
    host.restart()
    for scenario in scenarios:
        settle(host, scenario)
    yield total("untouched cluster", grade_all(host, scenarios, wait=0), lambda s, g: g.points == 0)
    for scenario in scenarios:
        done = host.run(f"set -e\n{scenario.solutions[0].read_text()}", user="candidate", timeout=120)
        if done.code:
            yield Step(False, scenario.name, f"stopped: {why(done, 120)}")
    yield total("all solutions", grade_all(host, scenarios, SOLUTION), lambda s, g: g.full)
    host.restart()
    yield total("after a restart", grade_all(host, scenarios, RESTARTED), lambda s, g: g.full)

    for again in scenarios:
        spaces = [s.namespace for s in scenarios if s is not again]
        strays = reset_scenario(host, again, others=spaces)
        fresh = grade(host, again, wait=0)
        others = grade_all(host, [s for s in scenarios if s is not again], WRONG)
        kept = total("", others, lambda s, g: g.full)
        text = f"{fresh.problem or points(fresh)}, " + ("the others keep theirs" if kept.ok else f"but {kept.text}")
        text += f". These belong to no task: {', '.join(strays)}" if strays else ""
        yield Step(kept.ok and not strays and not fresh.problem and fresh.points == 0, f"reset {again.name}", text)
        host.do(f"set -e\n{again.solutions[0].read_text()}", user="candidate", timeout=120)
    left = clear_host(host)
    yield Step(not left, "cluster is clean again", ", ".join(left))


def total(name: str, grades: list[tuple[Scenario, Grade]], right: Callable[[Scenario, Grade], bool]) -> Step:
    wrong = [f"\n{s.name}: {explain(g)}" for s, g in grades if g.problem or not right(s, g)]
    text = f"{sum(g.points for _, g in grades)} of {sum(g.total for _, g in grades)} points"
    return Step(not wrong, name, text + "".join(wrong))


def explain(result: Grade) -> str:
    failed = ", ".join(f"{r.title} ({r.reason})" for r in result.results if not r.passed)
    return result.problem or points(result) + (f", failed: {failed}" if failed else "")


def untouched(result: Grade, harm: str) -> Step:
    name = "untouched cluster"
    passed = ", ".join(f'"{r.title}"' for r in result.results if r.passed)
    if result.problem or harm:
        return Step(False, name, result.problem or harm)
    if passed:
        return Step(False, name, f"{points(result)}. These checks pass before any work: {passed}")
    return Step(True, name, points(result))


def judge(file: Path, result: Grade) -> Step:
    if result.problem:
        return Step(False, file.name, result.problem)
    if file.name.startswith("wrong-"):
        lost = not result.full
        return Step(lost, file.name, points(result) + ("" if lost else ", but a wrong answer must lose points"))
    failed = "".join(f"\n{r.title}: {r.reason}" for r in result.results if not r.passed)
    return Step(result.full, file.name, points(result) + failed)


def points(result: Grade) -> str:
    return f"{result.points} of {result.total} points"


def damage(host: Host, scenario: Scenario, strays=False) -> str:
    """What a scenario did outside its own namespace, that would get in the way of other tasks in an exam.

    With `strays`, new objects are allowed anywhere: learners forget the namespace, so a wrong answer may do it too.
    """
    before, now = baseline(host), objects(host)
    after = checksums(now)
    for name, checksum in before.items():
        if after.get(name) != checksum:
            return f"changed an object of the cluster itself: {name}"
    for name, item in now.items():
        if not strays and name not in before and not belongs(name, item, scenario.namespace, before):
            return f"{name} is outside the namespace, so its name must start with '{scenario.namespace}'"
    return ""
