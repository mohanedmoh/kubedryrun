"""Reads YAML files with a fixed set of keys, and says exactly what is wrong with them."""

import difflib
from pathlib import Path

import yaml

from . import Problem

KINDS = {str: "text", int: "a whole number", bool: "true or false", list: "a list", dict: "a list of keys and values"}


class Values(dict):
    """The values of a file, plus the line of each key."""

    def __init__(self, values: dict, path: Path, lines: dict[str, int]):
        super().__init__(values)
        self.path, self.lines = path, lines

    def problem(self, key: str, text: str) -> Problem:
        return Problem(text, self.path, self.lines.get(key))


def read_lines(path: Path) -> list[str]:
    """The lines of a simple list, without empty ones and comments."""
    return [line.strip() for line in path.read_text().splitlines() if line.strip() and not line.startswith("#")]


def read_yaml(path: Path, needed: dict[str, type], optional: dict[str, type] | None = None) -> Values:
    text = path.read_text()
    try:
        node = yaml.compose(text, Loader=yaml.SafeLoader)
        values = yaml.safe_load(text)
    except yaml.YAMLError as error:
        mark = getattr(error, "problem_mark", None)
        raise Problem(f"not valid YAML: {getattr(error, 'problem', error)}", path, mark and mark.line + 1) from None
    if not isinstance(values, dict):
        raise Problem("expected keys and values", path)
    lines = {key.value: key.start_mark.line + 1 for key, _ in node.value}
    return check_keys(Values(values, path, lines), needed, optional or {})


def check_keys(values: Values, needed: dict[str, type], optional: dict[str, type], where: str = "") -> Values:
    known = {**needed, **optional}
    for key, value in values.items():
        if key not in known:
            close = difflib.get_close_matches(str(key), known, 1)
            hint = f". Did you mean '{close[0]}'?" if close else ""
            raise values.problem(key, f"{where}unknown key '{key}'{hint}")
        if type(value) is not known[key]:
            raise values.problem(key, f"{where}'{key}' must be {KINDS[known[key]]}")
        if known[key] is list and not all(isinstance(item, str) for item in value):
            raise values.problem(key, f"{where}'{key}' must be a list of texts")
        if not value and known[key] in (str, list, dict):
            raise values.problem(key, f"{where}'{key}' must not be empty")
    for key in needed:
        if key not in values:
            raise Problem(f"{where}'{key}' is missing", values.path)
    return values
