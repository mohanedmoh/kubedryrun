"""Makes a new scenario that already works, to be changed step by step."""

import re
from pathlib import Path

from . import ROOT, Problem, exams
from .cli import closest
from .exams import all_exams, load_exam
from .scenarios import load_scenarios

TEMPLATE = ROOT / "engine/template"


def new(path: str) -> Path:
    parts = path.strip("/").removeprefix("exams/").split("/")
    if len(parts) != 3 or not all(parts):
        raise Problem("Say where it belongs: ./dryrun new <exam>/<domain>/<name>, for example\n" + examples())
    key, domain_key, name = parts
    if key not in all_exams():
        raise Problem(f"There is no exam '{key}'. {closest(key, all_exams())}")
    exam = load_exam(key)
    if domain_key not in exam.domains:
        raise Problem(f"The exam '{key}' has no domain '{domain_key}'. {closest(domain_key, exam.domains)}")
    if not re.fullmatch(r"[a-z][a-z0-9]*(-[a-z0-9]+)*", name) or len(name) > 60:
        raise Problem(f"'{name}' does not work as a name. Use small letters, digits and dashes")
    for other in (s for k in all_exams() for s in load_scenarios(load_exam(k), lambda _: None)):
        if other.name == name:
            raise Problem(f"There is already a scenario '{name}'")
        if other.namespace in name or name in other.namespace:
            raise Problem(f"The name must not contain the namespace '{other.namespace}' of {other.name}, or the reverse")

    folder = exams.EXAMS / key / domain_key / name
    folder.mkdir(parents=True)
    for file in sorted(TEMPLATE.iterdir()):
        text = file.read_text().replace("NAMESPACE", name).replace("SKILL", next(iter(exam.domains[domain_key].skills)))
        (folder / file.name).write_text(text)
    return folder


def examples() -> str:
    domains = [(key, domain) for key in all_exams() for domain in load_exam(key).domains]
    return "\n".join(f"  ./dryrun new {key}/{domain}/my-scenario" for key, domain in domains)
