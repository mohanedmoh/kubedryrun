"""The engine behind ./dryrun. It knows nothing about a particular exam: see exams/*/exam.yaml."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class Problem(Exception):
    """Something the user can fix. It is shown as it is, without a traceback."""

    def __init__(self, text: str, path: Path | None = None, line: int | None = None):
        super().__init__(text)
        self.text, self.path, self.line = text, path, line

    def __str__(self):
        if not self.path:
            return self.text
        path = self.path.relative_to(ROOT) if self.path.is_relative_to(ROOT) else self.path
        return f"{path}:{self.line}: {self.text}" if self.line else f"{path}: {self.text}"


def say(text: str) -> None:
    """Tells the user what is going on. Not part of a command's result, so it goes to stderr."""
    print(text, file=sys.stderr, flush=True)
