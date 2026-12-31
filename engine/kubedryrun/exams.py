"""An exam is a folder with an exam.yaml. Everything that makes it that exam is in there."""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

from . import ROOT, Problem
from .data import Values, check_keys, read_yaml

if TYPE_CHECKING:
    from .scenarios import Scenario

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
OWN = {"own_cluster": str, "own_hosts": list}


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
    own_cluster: str | None = None  # the layout for scenarios that break their cluster
    own_hosts: list[str] = field(default_factory=list)  # each of them gets one such scenario

    def layout(self, host: str) -> str:
        return self.own_cluster if self.own_cluster and host in self.own_hosts else self.cluster

    def host_for(self, scenario: "Scenario") -> str:
        """Where a scenario is tried when it is alone."""
        return (self.own_hosts if scenario.own_cluster else self.hosts)[0]

    def domain_of(self, skill: str) -> str | None:
        return next((d.key for d in self.domains.values() if skill in d.skills), None)


def all_exams(folder: Path | None = None) -> list[str]:
    return sorted(path.parent.name for path in (folder or EXAMS).glob("*/exam.yaml"))


def load_exam(key: str, folder: Path | None = None) -> Exam:
    folder = folder or EXAMS
    path = folder / key / "exam.yaml"
    if key not in all_exams(folder):
        raise Problem(f"There is no exam '{key}'. There is: {', '.join(all_exams(folder))}")
    values = read_yaml(path, KEYS, OWN)
    if "own_hosts" in values and "own_cluster" not in values:
        raise values.problem("own_hosts", "'own_hosts' needs a layout for them: 'own_cluster'")
    if "own_cluster" in values and "own_hosts" not in values:
        raise values.problem("own_cluster", "'own_cluster' needs the names of the hosts: 'own_hosts'")
    if both := [name for name in values.get("own_hosts", []) if name in values["hosts"]]:
        raise values.problem("own_hosts", f"'{both[0]}' is in 'hosts' and in 'own_hosts'")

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
