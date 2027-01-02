"""The commands of ./dryrun."""

import difflib
import json
import os
import sys
from collections.abc import Callable
from functools import partial
from typing import NamedTuple

from . import ROOT, Problem, proxy, say


class Command(NamedTuple):
    usage: list[tuple[str, str]]  # how to call it, what it does
    run: Callable[[list[str]], int | None]


COMMANDS: dict[str, Command] = {}


def command(*usage: tuple[str, str]):
    """Adds a function to the list of commands. The first word of its usage is its name."""

    def add(run):
        COMMANDS[usage[0][0].split()[0]] = Command(list(usage), run)
        return run

    return add


def count(number: int, thing: str) -> str:
    return f"{number} {thing}" if number == 1 else f"{number} {thing}s"


def closest(word: str, known, otherwise: str | None = None) -> str:
    """A hint for a word that is not known."""
    close = difflib.get_close_matches(word, known, 1)
    return f"Did you mean '{close[0]}'?" if close else otherwise or f"There is: {', '.join(known)}"


def take(args: list[str], option: str) -> str | None:
    """Removes an option and its value from the arguments, and returns the value."""
    if option not in args:
        return None
    place = args.index(option)
    if place + 1 == len(args):
        raise Problem(f"{option} needs a value")
    args.pop(place)
    return args.pop(place)


def no_more(command: str, args: list[str], names=0) -> None:
    """Refuses what a command does not know. Without this it would be ignored silently."""
    unknown = [arg for arg in args if arg.startswith("-")] or args[names:]
    if unknown:
        usage = "\n".join(f"  ./dryrun {usage}" for usage, _ in COMMANDS[command].usage)
        raise Problem(f"I do not know what to do with '{unknown[0]}'. This works:\n{usage}")


def known_skill(skill: str | None) -> str | None:
    from .exams import all_exams, load_exam

    skills = [s for key in all_exams() for domain in load_exam(key).domains.values() for s in domain.skills]
    if skill and skill not in skills:
        raise Problem(f"There is no skill '{skill}'. {closest(skill, skills)}")
    return skill


@command(("new <exam>/<domain>/<name>", "create a working scenario to edit"))
def new(args):
    from .new import new

    no_more("new", args, names=1)
    folder = new(args[0] if args else "").relative_to(ROOT, walk_up=True)
    print(f"Created {folder}. It already works:\n")
    print(f"  ./dryrun test {folder.name}\n")
    print("Change it step by step, and test again. docs/adding-a-scenario.md explains every file.")


@command(
    ("test [name...]", "prove that the checks fail before the solution and pass after it"),
    ("test --together [name...]", "prove that they work on one cluster at the same time, as in an exam"),
    ("test [--together] <exam>", "the same for all scenarios that count for an exam"),
)
def test(args):
    from . import hosts, prove, session
    from .exams import all_exams, load_exam
    from .lint import lint
    from .scenarios import counting_for, find

    at_once = "--together" in args
    args = [arg for arg in args if arg != "--together"]
    no_more("test", args, names=len(args))
    session.protect()
    named = [arg for arg in args if arg in all_exams()]
    if named and len(named) < len(args):
        raise Problem("Name exams or scenarios, but not both at once")
    exams = [load_exam(key) for key in named or all_exams()]
    if named:
        chosen = [scenario for exam in exams for scenario in counting_for(exam)]
    else:
        chosen = [find(name) for name in args] or every_scenario()
    found = lint(list(dict.fromkeys(scenario.name for scenario in chosen)) if args else [])
    print(*found, sep="\n", end="\n\n" if found else "")
    if any(finding.level == "error" for finding in found):
        return 1
    if at_once:
        for scenario in [s for s in chosen if s.own_cluster]:
            print(f"{scenario.name} needs a cluster of its own, so it is not part of this.")
        chosen = [scenario for scenario in chosen if not scenario.own_cluster]
        names = {scenario.name for scenario in chosen}
        everything = [(exam, [s for s in counting_for(exam) if s.name in names]) for exam in exams]
        jobs = [
            (f"{exam.key}, all at once", exam, exam.hosts[0], partial(prove.together, scenarios=some))
            for exam, some in everything
            if some
        ]
    else:
        homes = {scenario.exam: load_exam(scenario.exam) for scenario in chosen}
        jobs = [(s.name, homes[s.exam], homes[s.exam].host_for(s), partial(prove.prove, scenario=s)) for s in chosen]
    failed = []
    for name, exam, where, proof in jobs:
        host = hosts.ensure(exam, where)
        print(name)
        try:
            for step in proof(exam, host):
                print_step(*step)
                failed += [] if step.ok else [name]
        except Problem as problem:
            print_step(False, "setup", str(problem))
            failed.append(name)
        print()
    names = list(dict.fromkeys(failed))
    result = f"{len(names)} not proven: {', '.join(names)}" if names else "all proven"
    print(f"{count(len({s.name for s in chosen}), 'scenario')}, {result}")
    return 1 if names else 0


def print_step(ok: bool, name: str, text: str) -> None:
    first, *more = text.split("\n")
    print(f"  {'ok  ' if ok else 'FAIL'}  {name:<30}  {first}".rstrip())
    for line in more:
        print(" " * 40 + line)


def every_scenario() -> list:
    from .exams import all_exams, load_exam
    from .scenarios import load_scenarios

    return [scenario for key in all_exams() for scenario in load_scenarios(load_exam(key), lambda _: None)]


@command(("lint [name...]", "quick checks of scenarios, needs no cluster"))
def lint(args):
    from .lint import lint
    from .scenarios import find

    no_more("lint", args, names=len(args))
    names = [find(name).name for name in args]
    found = lint(names)
    for finding in found:
        print(finding)
    levels = [finding.level for finding in found]
    summary = [count(levels.count(level), level) for level in ("error", "warning") if level in levels]
    print(", ".join([count(len(names) or len(every_scenario()), "scenario"), *(summary or ["no problems"])]))
    return 1 if "error" in levels else 0


@command(
    ("try <name>", "solve it in a shell, and get it graded"),
    ("try --failed", "everything that you tried but did not solve"),
    ("try --skill <skill>", "everything on one official skill"),
    ("try <name> --browser", "solve it on the exam page"),
)
def try_(args):
    from . import practice, session, steps

    skill = known_skill(take(args, "--skill"))
    names = [arg for arg in args if arg not in ("--failed", "--browser")]
    no_more("try", names, names=len(names))
    session.protect()
    scenarios = practice.choose(names, "--failed" in args, skill)
    if scenarios and "--browser" in args:
        from . import web

        if len(scenarios) > 1:
            raise Problem("The page shows one question at a time: ./dryrun try <name> --browser")
        say(f"Preparing {scenarios[0].name} ...")
        with steps.follow():
            one = web.Practice(scenarios[0])
            terminal = web.open_terminal([one.host])
        web.serve(web.Page(None, terminal, practice=one))
    elif scenarios:
        practice.practise(scenarios)


@command(("open", "the start page in the browser: take an exam, practise, and read earlier reports"))
def open_(args):
    from . import web

    no_more("open", args)
    web.serve(web.Page(None, "", home=True))


@command(
    ("exam [<exam>]", "a timed exam in the browser, or go on with an unfinished one"),
    ("exam --seed <number>", "the same number gives the same tasks, whatever you tried before"),
    ("exam --discard", "throw an unfinished exam away"),
)
def exam(args):
    from . import session, steps, web
    from .exams import all_exams

    seed = take(args, "--seed")
    if seed and not seed.isdecimal():
        raise Problem(f"--seed needs a number, for example 7, and not '{seed}'")
    keys = [arg for arg in args if arg != "--discard"]
    no_more("exam", keys, names=1)
    if "--discard" in args:
        print("The exam was thrown away." if session.discard() else "There is no unfinished exam.")
        return
    known = all_exams()
    if keys and keys[0] not in known:
        raise Problem(f"There is no exam '{keys[0]}'. {closest(keys[0], known)}")

    last = session.load()
    if last and last.state != "done":
        if seed or keys and keys[0] != last.exam.key:
            session.protect()
        say(f"Going on with your exam: {last.exam.title}")
        begin = last.connect
    else:
        if not keys and len(known) > 1:
            raise Problem(f"Say which one: ./dryrun exam {' or '.join(known)}")
        last = session.Session.new((keys or known)[0], int(seed) if seed else None)
        say(f"Preparing {count(len(last.tasks), 'task')} for the exam {last.exam.title}.")
        say("This takes a few minutes. The clock starts when everything is ready.")
        begin = last.start
    with steps.follow():
        begin()
        terminal = web.open_terminal(list(last.hosts.values()))
    for name in sorted(last.lost):
        say(f"The cluster {name} was removed or replaced, so the work on it is gone.")
    web.serve(web.Page(last, terminal))


@command(("reset <name or number>", "start one question again, while you practise or during an exam"))
def reset(args):
    from . import grade, hosts, reset, session
    from .exams import load_exam
    from .scenarios import find

    if not args:
        raise Problem("Say which one: ./dryrun reset <name>, or the number of a task in your exam")
    no_more("reset", args, names=1)
    unfinished = session.load()
    if unfinished and unfinished.state != "done":
        return reset_task(unfinished.tasks, args[0])
    scenario = find(args[0])
    exam = load_exam(scenario.exam)
    host = hosts.ensure(exam, exam.host_for(scenario))
    try:
        if scenario.own_cluster:
            reset.reset_host(exam, host)
            reset.start(host, scenario)
            strays = []
        else:
            strays = reset.reset_scenario(host, scenario)
    except reset.Stuck as problem:
        raise Problem(f"{problem.text}\nOr leave your shell and run ./dryrun try {scenario.name} again.") from None
    result = grade.grade(host, scenario, wait=0)
    if result.problem or result.points:
        passed = ", ".join(r.title for r in result.results if r.passed)
        raise Problem(result.problem or f"The start of {scenario.name} is wrong. These checks already pass: {passed}")
    print_reset(scenario.name, host.name, strays)


def reset_task(tasks: list, wanted: str) -> None:
    """During an exam, only the page may do it. It knows all tasks and saves what has happened."""
    from . import web

    found = [task for task in tasks if wanted in (str(task.number), task.scenario.name)]
    if not found:
        raise Problem(f"'{wanted}' is not in your exam. It has the tasks 1 to {len(tasks)}.")
    strays = web.press(f"/reset/{found[0].number}")["strays"]
    print_reset(f"Task {found[0].number}", found[0].host, strays)


def print_reset(name: str, host: str, strays: list[str]) -> None:
    print(f"{name} starts again on {host}.")
    if strays:
        print("These belong to no task, so they were not touched: " + ", ".join(strays))


@command(("list [--skill <skill>]", "all scenarios by domain, with your last result"))
def list_(args):
    from . import progress

    skill = known_skill(take(args, "--skill"))
    no_more("list", args)
    print(progress.overview(skill))


@command(("progress", "what is solved so far, and which skills are weakest"))
def progress(args):
    from . import progress

    no_more("progress", args)
    print(progress.summary())


@command(("doctor", "check this machine, with a report for an issue"))
def doctor(args):
    from . import doctor

    no_more("doctor", args)
    return doctor.run()


@command(("down", "remove our clusters and containers"))
def down(args):
    from . import hosts, session

    no_more("down", args)
    session.protect()
    removed = hosts.remove_all()
    print(f"Removed {', '.join(removed)}" if removed else "There is nothing to remove.")


@command(("affected [file...]", "for CI: what to test after a change to these files"))
def affected(args):
    from .scenarios import SHARED, affected, groups

    print("engine=" + ("true" if any(path.startswith(SHARED) for path in args) else "false"))
    print("scenarios=" + json.dumps([" ".join(group) for group in groups(affected(args))]))


@command(("images", "for CI: prepare the images for the clusters and the terminal"))
def images(args):
    from . import hosts, terminal
    from .exams import all_exams, load_exam

    no_more("images", args)
    names = [hosts.node_image(load_exam(key)) for key in all_exams()]
    print(*dict.fromkeys(names), terminal.base_image(), sep="\n")


@command(("unit [--cluster]", "the engine's own tests; with --cluster also those that need one"))
def unit(args):
    import pytest

    skipped = [] if "--cluster" in args else [f"--ignore={ROOT}/engine/tests/cluster"]
    return pytest.main(["-c", f"{ROOT}/engine/pytest.ini", *skipped, *(a for a in args if a != "--cluster")])


def overview() -> str:
    rows = [row for c in COMMANDS.values() for row in c.usage]
    width = max(len(usage) for usage, _ in rows)
    return "\n".join(f"./dryrun {usage:<{width}}  {text}" for usage, text in rows)


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("help", "-h", "--help"):
        print(overview())
        return 0
    name, *args = argv
    if name not in COMMANDS:
        hint = closest(name, COMMANDS, "Run ./dryrun to see all commands.")
        print(f"There is no command '{name}'. {hint}", file=sys.stderr)
        return 2
    os.environ.update(proxy.settings())  # kind and docker take them from there
    try:
        return COMMANDS[name].run(args) or 0
    except Problem as problem:
        print(problem, file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nStopped.", file=sys.stderr)
        return 130
