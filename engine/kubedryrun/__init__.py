"""The engine behind ./dryrun. It knows nothing about a particular exam: see exams/*/exam.yaml."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class Problem(Exception):
    """Something the user can fix. The text is shown as it is, without a traceback."""
