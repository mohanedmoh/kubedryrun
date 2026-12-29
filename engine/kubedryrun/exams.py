"""An exam is a folder with an exam.yaml. Everything that makes it that exam is in there."""

import os
from dataclasses import dataclass
from pathlib import Path

from . import ROOT, Problem
from .data import Values, check_keys, read_yaml

EXAMS = Path(os.environ.get("KUBEDRYRUN_EXAMS", ROOT / "exams"))

KEYS = {
    "title": str,
    "node_image": str,
    "minutes": int,
    "tasks": int,
    "pass_mark": int,
    "cluster": str,
    "hosts": list,
    "docs": list,
    "domains": dict,
}


@dataclass(frozen=True)
class Domain:
    key: str
    title: str
    weight: int  # percent
    skills: dict[str, str]  # short name: official wording


@dataclass(frozen=True)
class Exam:
    key: str
    path: Path
    title: str
    node_image: str
    minutes: int
    tasks: int
    pass_mark: int  # percent
    cluster: str  # a folder in clusters/
    hosts: list[str]
    docs: list[str]  # sites that are allowed in the exam
    domains: dict[str, Domain]

    def domain_of(self, skill: str) -> str | None:
        return next((d.key for d in self.domains.values() if skill in d.skills), None)


def all_exams(folder: Path | None = None) -> list[str]:
    return sorted(path.parent.name for path in (folder or EXAMS).glob("*/exam.yaml"))


def load_exam(key: str, folder: Path | None = None) -> Exam:
    folder = folder or EXAMS
    path = folder / key / "exam.yaml"
    if key not in all_exams(folder):
        raise Problem(f"There is no exam '{key}'. There is: {', '.join(all_exams(folder))}")
    values = read_yaml(path, KEYS)

    domains: dict[str, Domain] = {}
    for name, content in values["domains"].items():
        where = f"domains.{name}: "
        if not isinstance(content, dict):
            raise values.problem("domains", f"{where}expected keys and values")
        fields = Values(content, path, {})
        check_keys(fields, {"title": str, "weight": int, "skills": dict}, {}, where)
        for skill in fields["skills"]:
            if any(skill in d.skills for d in domains.values()):
                raise values.problem("domains", f"the skill '{skill}' is in two domains")
        domains[name] = Domain(name, **fields)

    total = sum(d.weight for d in domains.values())
    if total != 100:
        raise values.problem("domains", f"the weights of the domains add up to {total}, not 100")
    return Exam(key=key, path=path.parent, **{**values, "domains": domains})
