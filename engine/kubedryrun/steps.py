"""What happens while somebody waits for a cluster or an exam.

First it is data, because the page shows it too. In the terminal it becomes lines, and all of it goes into a log.
"""

import shutil
import sys
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager, suppress
from datetime import datetime
from typing import NamedTuple

from . import can_draw, say, store

LOG = "kind.log"
WHERE = f"The log is in .kubedryrun/{LOG}"
PATIENCE = 2  # seconds before anything is shown. Most of the time, everything is there already
REDRAW = 0.5
EVERY = 30  # seconds between two lines if lines cannot be replaced, for example in CI


class Line(NamedTuple):
    name: str  # a cluster, or something else that takes a while
    text: str
    ready: bool


class Steps:
    """The steps of one start. Several clusters are made at the same time, so each has a line of its own."""

    def __init__(self, clock: Callable[[], float] = time.monotonic):
        self.clock, self.begin = clock, clock()
        self.lines: dict[str, Line] = {}
        self.notes: list[str] = []
        self.done = False

    @property
    def time(self) -> str:
        return minutes(int(self.clock() - self.begin))

    def data(self) -> dict:
        """For the page."""
        lines = [line._asdict() for line in list(self.lines.values())]
        return {"seconds": int(self.clock() - self.begin), "lines": lines, "notes": list(self.notes)}

    def text(self) -> str:
        """One line with everything that is not ready yet."""
        return f"{self.time}  " + ", ".join(f"{name}: {text}" for name, text, ready in list(self.lines.values()) if not ready)

    def block(self, columns: int) -> list[str]:
        """A few lines that are drawn again and again. None may be wider than the terminal."""
        lines = list(self.lines.values())
        width = max((len(line.name) for line in lines), default=0)
        rows = [f"  {name:<{width}}  {text}" for name, text, _ in lines]
        return [row[: columns - 1] for row in ["", *rows, f"  {self.time} so far. {WHERE}"]]


current: Steps | None = None
logged = False  # whether this command has begun its log
writing = threading.Lock()


@contextmanager
def follow() -> Iterator[Steps]:
    """Shows the steps until everything inside is done. Inside of another one, both are the same start."""
    global current
    if current:
        yield current
        return
    steps, ended = Steps(), threading.Event()
    current = steps
    thread = threading.Thread(target=show, args=[steps, ended], daemon=True)
    thread.start()
    try:
        yield steps
        steps.done = True
    finally:
        current = None
        ended.set()
        thread.join()


def step(name: str, text: str, ready: bool = False) -> None:
    """Says what `name` does now. Outside of follow() nobody waits for it."""
    if steps := current:
        steps.lines[name] = Line(name, text, ready)
        log(name, text)


def note(text: str) -> None:
    """Something that matters longer than a step, so it stays on the page while the steps go on."""
    say(text)
    if steps := current:
        steps.notes.append(text)


def log(name: str, text: str) -> None:
    """Every line has the time and a name, because several clusters write at the same time."""
    global logged
    with writing, suppress(OSError):  # on a full disk, the reason for that is more important than the log
        if not logged:
            store.save(LOG, "")
            logged = True
        store.append(LOG, f"{datetime.now():%H:%M:%S}  {name}  {text}")


def show(steps: Steps, ended: threading.Event) -> None:
    if ended.wait(PATIENCE):
        return
    draws = can_draw()
    if not draws:
        say(WHERE)
    while True:
        if draws:
            draw(steps.block(shutil.get_terminal_size().columns))
        elif steps.lines:
            say(steps.text())
        if ended.wait(REDRAW if draws else EVERY):
            break
    if steps.done:
        say(f"Ready after {steps.time}.")
    elif draws:
        sys.stderr.write("\x1b[J")


def draw(lines: list[str]) -> None:
    """Leaves the cursor on the first line, so the next text replaces all of them. That may also be one from say()."""
    sys.stderr.write("\n".join(f"{line}\x1b[K" for line in lines) + f"\x1b[J\x1b[{len(lines) - 1}A\r")
    sys.stderr.flush()


def minutes(seconds: float) -> str:
    whole, rest = divmod(round(seconds), 60)
    return f"{whole}:{rest:02}"
