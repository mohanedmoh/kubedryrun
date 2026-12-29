"""The commands of ./dryrun."""

import difflib
import sys
from collections.abc import Callable
from typing import NamedTuple

from . import ROOT, Problem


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
        close = difflib.get_close_matches(name, COMMANDS, 1)
        hint = f"Did you mean '{close[0]}'?" if close else "Run ./dryrun to see all commands."
        print(f"There is no command '{name}'. {hint}", file=sys.stderr)
        return 2
    try:
        return COMMANDS[name].run(args) or 0
    except Problem as problem:
        print(problem, file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nStopped.", file=sys.stderr)
        return 130
