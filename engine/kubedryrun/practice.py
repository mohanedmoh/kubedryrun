"""Practising scenarios in the terminal: read the question, solve it in a shell, see what is missing."""

import sys
import time
from collections.abc import Iterable
from datetime import datetime

from . import Problem, hosts, progress
from .exams import all_exams, load_exam
from .grade import Grade, grade
from .hosts import Host
from .reset import reset_host
from .scenarios import Scenario, counting_for, find
from .snapshot import checksums, objects
from .start import start
from .state import footprint
from .steps import step


def choose(names: list[str], failed: bool, skill: str | None) -> list[Scenario]:
    if names:
        return [find(name) for name in names]
    exams = [load_exam(key) for key in all_exams()]
    if failed:
        found = once(scenario for exam in exams for scenario in progress.unsolved(exam))
        if not found:
            print("Everything that you tried is solved.")
        return found
    if skill:
        found = once(s for exam in exams for s in counting_for(exam) if skill in s.skills)
        if not found:
            raise Problem(f"There is no scenario for '{skill}' yet. You could add the first one: ./dryrun new")
        return found
    raise Problem("Say which one: ./dryrun try <name>, or --failed, or --skill <skill>. ./dryrun list shows them all.")


def once(scenarios: Iterable[Scenario]) -> list[Scenario]:
    """Each one as part of its own exam, also if it counts for several. So one cluster is enough for all of them."""
    return [find(name) for name in dict.fromkeys(scenario.name for scenario in scenarios)]


def practise(scenarios: list[Scenario]) -> None:
    if not has_terminal():
        raise Problem("This needs a terminal, because it opens a shell for you.")
    run = f"{datetime.now():%Y%m%d-%H%M%S}"
    for number, scenario in enumerate(scenarios, 1):
        if not one(scenario, run, last=number == len(scenarios)):
            break
    print("The cluster stays, so the next start is quick. ./dryrun down removes it.")


def one(scenario: Scenario, run: str, last: bool) -> bool:
    """Practises one scenario until the learner has enough. Returns whether to go on with the next one."""
    exam = load_exam(scenario.exam)
    host = hosts.ensure(exam, exam.host_for(scenario))
    helped, resets, key = False, 0, "a"
    while key in "ac":
        if key == "a":
            print(f"\nPreparing {scenario.name} on {host.name} ...", flush=True)
            reset_host(exam, host)
            start(host, scenario)
            leave_question(host, scenario)
            untouched, seconds = traces(host, scenario), 0.0
            print(introduction(scenario))
        begin = time.monotonic()
        host.shell()
        seconds += time.monotonic() - begin

        print("\nChecking ...", flush=True)
        attempted = traces(host, scenario) != untouched  # before grading, because a check may create something itself
        result = grade(host, scenario)
        print(report(scenario, result, seconds, attempted))
        if not result.problem:
            options = {"attempted": attempted, "help": helped, "resets": resets}
            progress.save(scenario, result, run=run, mode="practice", seconds=round(seconds), **options)

        while (key := ask(last)) == "s":
            helped = True
            print(solution(scenario))
        resets += key == "a"
    return key == "n"


class Practice:
    """The same on the exam page: one scenario without a clock, and the solution is one click away."""

    def __init__(self, scenario: Scenario):
        self.scenario = scenario
        self.exam = load_exam(scenario.exam)
        self.host = hosts.ensure(self.exam, self.exam.host_for(scenario))
        self.run, self.helped, self.resets = f"{datetime.now():%Y%m%d-%H%M%S}", False, -1
        self.again()

    def again(self) -> None:
        reset_host(self.exam, self.host)
        step("question", "Preparing it")
        start(self.host, self.scenario)
        step("question", "Ready", ready=True)
        self.untouched, self.begin = traces(self.host, self.scenario), time.monotonic()
        self.resets += 1

    def check(self) -> tuple[Grade, bool]:
        """The grade, and whether the learner has done something."""
        seconds = round(time.monotonic() - self.begin)
        attempted = traces(self.host, self.scenario) != self.untouched
        result = grade(self.host, self.scenario)
        if not result.problem:
            options = {"attempted": attempted, "help": self.helped, "resets": self.resets}
            progress.save(self.scenario, result, run=self.run, mode="practice", seconds=seconds, **options)
        return result, attempted

    def solution(self) -> str:
        self.helped = True
        return self.scenario.solutions[0].read_text().strip()


def ask(last: bool) -> str:
    choices = {"c": "continue", "a": "start again", "s": "show the solution", "n": "next scenario", "q": "quit"}
    if last:
        del choices["n"]
    while True:
        try:
            key = input("\n" + "   ".join(f"[{k}] {text}" for k, text in choices.items()) + ": ").strip().lower()[:1]
        except EOFError:
            return "q"
        if key in choices:
            return key


def introduction(scenario: Scenario) -> str:
    line = "-" * 78
    return f"""
{line}
{scenario.title}  ({scenario.points} points, about {scenario.minutes} minutes)

{scenario.question.strip()}
{line}
Solve it in this shell, and type exit when you are done. The question is also in ~/question.md.
Allowed in the exam: {" ".join(scenario.docs)}
"""


def report(scenario: Scenario, result: Grade, seconds: float, attempted: bool) -> str:
    if result.problem:
        return f"\nNot graded: {result.problem}"
    lines = [""]
    for r in result.results:
        lines.append(f"  {'ok  ' if r.passed else 'FAIL'}  {r.points}  {r.title}")
        lines += [] if r.passed else [f"           {text}" for text in r.reason.splitlines()]
    minutes, rest = divmod(round(seconds), 60)
    verdict = "Solved! " if result.full else ""
    lines += ["", f"{verdict}{result.points} of {result.total} points in {minutes}:{rest:02} (target {scenario.minutes}:00)"]
    if not attempted:
        lines.append("You changed nothing, so this does not count as an attempt.")
    return "\n".join(lines)


def solution(scenario: Scenario) -> str:
    parts = [scenario.solutions[0].read_text().strip(), "\n".join(["Read more:", *scenario.docs])]
    if scenario.based_on:
        parts.append("\n".join(["The idea comes from:", *scenario.based_on]))
    return "\n" + "\n\n".join(parts)


def leave_question(host: Host, scenario: Scenario) -> None:
    host.do("cat > ~/question.md", user="candidate", stdin=scenario.question)


def traces(host: Host, scenario: Scenario) -> object:
    """Changes as soon as a learner has done something that could count."""
    if scenario.own_cluster:
        return footprint(host)
    files = "find /opt/course -type f -exec sha256sum {} +; find /opt/course"
    images = "podman images --format '{{.Repository}}:{{.Tag}} {{.ID}}'"
    return checksums(objects(host)), host.do(files), host.run(images, user="candidate").out


def has_terminal() -> bool:
    return sys.stdin.isatty() and sys.stdout.isatty()
