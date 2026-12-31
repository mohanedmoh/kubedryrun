"""A scenario is a folder: exams/<exam>/<domain>/<name>/."""

import difflib
import math
import re
from collections.abc import Callable, Iterator
from contextlib import suppress
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path, PurePosixPath

from . import Problem, bash, exams
from .data import Values, check_keys, read_yaml
from .exams import Exam, load_exam


@dataclass(frozen=True)
class Check:
    points: int
    title: str
    line: int


@dataclass(frozen=True)
class Scenario:
    name: str
    exam: str
    domain: str
    path: Path
    title: str
    skills: list[str]
    namespace: str
    minutes: int
    docs: list[str]
    starts_broken: bool = False
    own_cluster: bool = False  # it breaks its cluster, so no other scenario can be there
    based_on: list[str] = field(default_factory=list)  # links to the work of others, which NOTICE names too
    also: dict[str, list[str]] = field(default_factory=dict)  # other exams for which it counts, with its skills there

    @cached_property
    def solutions(self) -> list[Path]:
        return [self.path / "solution.sh", *sorted(self.path.glob("solution-*.sh"))]

    @cached_property
    def wrong(self) -> list[Path]:
        return sorted(self.path.glob("wrong-*.sh"))

    @cached_property
    def question(self) -> str:
        return (self.path / "question.md").read_text()

    @cached_property
    def checks(self) -> list[Check]:
        path = self.path / "check.sh"
        try:
            return read_checks(path.read_text())
        except Problem as problem:
            raise Problem(problem.text, path, problem.line) from None

    def texts(self) -> Iterator[tuple[Path, str]]:
        """Every text file, also those in files/."""
        for path in sorted(p for p in self.path.rglob("*") if p.is_file()):
            try:
                yield path, path.read_text()
            except UnicodeDecodeError:
                pass

    @property
    def points(self) -> int:
        return sum(check.points for check in self.checks)


def read_scenario(path: Path, exam: Exam) -> Scenario:
    """The scenario in this folder, as part of an exam. That is its own exam, or one of those in `also`."""
    for name in ("meta.yaml", "question.md", "solution.sh", "check.sh"):
        if not (path / name).is_file():
            raise Problem(f"{name} is missing", path)
    meta = read_yaml(
        path / "meta.yaml",
        {"title": str, "skills": list, "namespace": str, "minutes": int, "docs": list},
        {"starts_broken": bool, "own_cluster": bool, "based_on": list, "also": dict},
    )
    also = Values(meta.get("also", {}), meta.path, dict.fromkeys(meta.get("also", {}), meta.lines.get("also")))
    check_keys(also, {}, dict.fromkeys(also, list), "also: ")
    guest = exam.key in also
    if guest:
        meta["skills"] = also[exam.key]
    elif path.parent.name not in exam.domains:
        raise Problem(f"it does not count for the exam '{exam.key}'", path)
    namespace = meta["namespace"]
    if not re.fullmatch(r"[a-z0-9]([-a-z0-9]{0,61}[a-z0-9])?", namespace):
        raise meta.problem("namespace", f"'{namespace}' is not a valid namespace. Use small letters, digits and dashes")
    if namespace == "default" or namespace.startswith("kube-"):
        raise meta.problem("namespace", f"'{namespace}' belongs to the cluster. Use one of your own")
    for skill in meta["skills"]:
        if not exam.domain_of(skill):
            if guest:
                raise meta.problem("also", f"'{skill}' is not a skill of the exam '{exam.key}'")
            known = ", ".join(exam.domains[path.parent.name].skills)
            raise meta.problem("skills", f"'{skill}' is not a skill of this exam. This domain has: {known}")
    domain = exam.domain_of(meta["skills"][0]) if guest else path.parent.name
    return Scenario(name=path.name, exam=exam.key, domain=domain, path=path, **meta)


def load_scenarios(exam: Exam, report: Callable[[Problem], None] | None = None) -> list[Scenario]:
    """The scenarios in the folder of an exam. What is wrong with one is raised, or given to `report` instead."""
    found = []
    for domain in sorted(p for p in exam.path.iterdir() if p.is_dir()):
        try:
            if domain.name not in exam.domains:
                raise Problem(f"not a domain of this exam. Its domains are: {', '.join(exam.domains)}", domain)
            for path in sorted(p for p in domain.iterdir() if p.is_dir()):
                try:
                    found.append(read_scenario(path, exam))
                except Problem as problem:
                    if not report:
                        raise
                    report(problem)
        except Problem as problem:
            if not report:
                raise
            report(problem)
    return found


def counting_for(exam: Exam) -> list[Scenario]:
    """What counts for an exam: its own scenarios, and those of other exams that say so. Broken ones are left out."""
    found = load_scenarios(exam, lambda _: None)
    for path in sorted(exam.path.parent.glob("*/*/*")):
        if path.is_dir() and path.parent.parent != exam.path:
            with suppress(Problem):
                scenario = read_scenario(path, exam)
                found += [scenario] if exam.key in scenario.also else []
    return found


def find(name: str, folder: Path | None = None, exam: str | None = None) -> Scenario:
    """Finds a scenario by its name, or by a path that ends with it, as part of its own exam or of another one."""
    folder = folder or exams.EXAMS
    paths = {p.name: p for p in folder.glob("*/*/*") if p.is_dir()}
    wanted = PurePosixPath(name).name
    if wanted not in paths:
        close = difflib.get_close_matches(wanted, paths, 1)
        hint = f"Did you mean '{close[0]}'?" if close else "Run ./dryrun list to see them all."
        raise Problem(f"There is no scenario '{wanted}'. {hint}")
    path = paths[wanted]
    return read_scenario(path, load_exam(exam or path.parent.parent.name, folder))


# A change to any of these can change the result of every scenario
SHARED = (
    *("engine/", "images/", "clusters/", ".github/workflows/"),
    *("versions.env", "images.txt", "images.lock", "dryrun"),
)
HARMLESS = ("engine/tests/", "engine/template/")


def affected(paths: list[str], folder: Path | None = None) -> list[Scenario]:
    """The scenarios that must be proven again after a change to these files, relative to the repo."""
    found = []
    for key in exams.all_exams(folder):
        for scenario in load_scenarios(load_exam(key, folder), lambda _: None):
            own = f"exams/{key}/{scenario.domain}/{scenario.name}/"
            if any(
                path.startswith((own, f"exams/{key}/exam.yaml"))
                or (path.startswith(SHARED) and not path.startswith(HARMLESS))
                for path in paths
            ):
                found.append(scenario)
    return found


def groups(scenarios: list[Scenario]) -> list[list[str]]:
    """Splits the scenarios over several machines. A machine makes one cluster only, as that takes longer than a proof."""
    names: dict[tuple, list[str]] = {}
    for scenario in scenarios:
        names.setdefault((scenario.exam, scenario.own_cluster), []).append(scenario.name)
    found = []
    for (_, own), some in names.items():
        machines = math.ceil(len(some) / (4 if own else 8))
        found += [some[start::machines] for start in range(machines)]
    return found


def read_checks(text: str) -> list[Check]:
    """The checks of a check.sh. They must be countable without running the script."""
    found = []
    for node, name, arguments in bash.commands(bash.parse(text)):
        if name != "check":
            continue
        line = bash.line(node)
        if node.parent.type != "program" or (node.next_sibling and node.next_sibling.type == "&"):
            raise Problem(
                "A check must stand on its own: not in an if, a loop or a function, "
                "not next to ||, && or |, and without > or &",
                line=line,
            )
        points = bash.literal(arguments[0]) if arguments else None
        if len(arguments) < 3 or not re.fullmatch(r"[1-9][0-9]?", points or ""):
            raise Problem('A check needs points, a title and a command: check 2 "The Pod runs" ready pod/web', line=line)
        title = bash.literal(arguments[1])
        found.append(Check(int(points), title if title is not None else arguments[1].text.decode(), line))
    return found
