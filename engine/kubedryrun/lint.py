"""Quick checks that need no cluster. Nothing from a scenario is run here."""

import difflib
import json
import re
import subprocess
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from . import ROOT, Problem, bash
from . import exams as exams_module
from .cli import closest
from .data import read_lines
from .exams import Exam, all_exams, load_exam
from .scenarios import Scenario, load_scenarios

FILES = ["meta.yaml", "question.md", "prepare.sh", "setup.yaml", "setup.sh", "solution.sh", "check.sh"]
NOTICE = ROOT / "NOTICE"
PATTERNS = ["solution-*.sh", "wrong-*.sh", "files/"]
NUMBERS = dict(zip("one two three four five six seven eight nine ten".split(), range(1, 11)))
FLAGS_WITH_VALUE = {"-n", "-l", "-o", "-c", "--namespace", "--selector", "--output", "--container", "--field-selector"}


@dataclass(frozen=True)
class Finding:
    path: Path
    line: int | None
    level: str  # error or warning
    text: str

    def __str__(self):
        return str(Problem(f"{self.level}: {self.text}", self.path, self.line))


def error(path: Path, text: str, line: int | None = None) -> Finding:
    return Finding(path, line, "error", text)


def lint(names: list[str], folder: Path | None = None) -> list[Finding]:
    """Findings for these scenarios, or for all if there are no names."""
    folder = folder or exams_module.EXAMS
    found: list[Finding] = []
    exams = {key: load_exam(key, folder) for key in all_exams(folder)}
    everything = [
        scenario
        for exam in exams.values()
        for scenario in load_scenarios(exam, lambda p: found.append(error(p.path or exam.path, p.text, p.line)))
    ]
    if names:
        found = [f for f in found if any(name in (f.path.name, f.path.parent.name) for name in names)]
    chosen = [s for s in everything if not names or s.name in names]
    for scenario in chosen:
        for rule in (files, meta, images, hosts, checks, scripts, mentioned):
            found += rule(scenario, exams[scenario.exam])
        found += counts(scenario, exams)
        found += unique(scenario, [s for s in everything if s is not scenario])
    return found + shellcheck([p for s in chosen for p in sorted(s.path.glob("*.sh"))])


def lines(scenario: Scenario) -> Iterator[tuple[Path, int, str]]:
    for path, text in scenario.texts():
        for number, line in enumerate(text.splitlines(), 1):
            yield path, number, line


# --- the rules -------------------------------------------------------------


def files(scenario: Scenario, exam: Exam) -> Iterator[Finding]:
    for path in sorted(scenario.path.iterdir()):
        if path.name.startswith(".") or path.name.endswith("~"):  # made by editors
            continue
        if path.name == "prepare.sh" and not scenario.own_cluster:
            yield error(path, "only a scenario with 'own_cluster: true' may have this file")
        if path.name in FILES or (path.name == "files" and path.is_dir()):
            continue
        if path.match("solution-*.sh") or path.match("wrong-*.sh"):
            continue
        close = difflib.get_close_matches(path.name, FILES, 1)
        hint = f"Did you mean '{close[0]}'?" if close else f"Allowed are: {', '.join(FILES + PATTERNS)}"
        yield error(path, f"unknown file. {hint}")


def meta(scenario: Scenario, exam: Exam) -> Iterator[Finding]:
    path = scenario.path / "meta.yaml"
    home = exam.domain_of(scenario.skills[0])
    if home != scenario.domain:
        yield error(path, f"the first skill, '{scenario.skills[0]}', belongs to the domain '{home}'")
    for link in scenario.docs:
        if not link.startswith(tuple(exam.docs)):
            yield error(path, f"{link} is not allowed in this exam. Allowed are: {', '.join(exam.docs)}")
    for link in scenario.based_on:
        if not str(link).startswith("https://"):
            yield error(path, f"based_on needs links that start with https://, and {link} is none")
        elif link not in NOTICE.read_text().split():
            yield error(path, f"{link} is not in NOTICE. Add it there, with its author and its licence")


def counts(scenario: Scenario, exams: dict[str, Exam]) -> Iterator[Finding]:
    """The exams for which it counts, and what they need for that."""
    path = scenario.path / "meta.yaml"
    lines = {text.split(":")[0]: number for number, text in enumerate(path.read_text().splitlines(), 1)}
    line = lines.get("also")
    for key in (scenario.exam, *scenario.also) if scenario.own_cluster else ():
        if key in exams and not exams[key].own_hosts:
            text = f"the exam '{key}' has no 'own_hosts', so it cannot give a scenario its own cluster"
            yield error(path, text, lines["own_cluster"])
    for key, skills in scenario.also.items():
        if key == scenario.exam:
            yield error(path, f"it is in the exam '{key}' already", line)
            continue
        if key not in exams:
            yield error(path, f"there is no exam '{key}'. {closest(key, exams)}", line)
            continue
        known = [skill for domain in exams[key].domains.values() for skill in domain.skills]
        for skill in skills:
            if skill not in known:
                yield error(path, f"'{skill}' is not a skill of the exam '{key}'. {closest(skill, known)}", line)
        for link in scenario.docs:
            if not link.startswith(tuple(exams[key].docs)):
                yield error(path, f"{link} is not allowed in the exam '{key}'", line)


def unique(scenario: Scenario, others: list[Scenario]) -> Iterator[Finding]:
    ports = {port: other.name for other in others for _, _, line in lines(other) for port in node_ports(line)}
    for path, number, line in lines(scenario):
        for port in node_ports(line):
            if port in ports:
                yield error(path, f"the node port {port} is already used by {ports[port]}", number)
    for other in others:
        if other.name == scenario.name:
            yield error(scenario.path, "there is another scenario with this name")
        mine, theirs = scenario.namespace, other.namespace
        if mine in theirs or theirs in mine:
            yield error(
                scenario.path / "meta.yaml",
                f"the namespace '{mine}' and '{theirs}' of {other.name} must not contain each other",
            )


def node_ports(line: str) -> list[str]:
    return re.findall(r"(?i)node[-_ ]?port\W{0,6}(3\d{4})\b", line)


def images(scenario: Scenario, exam: Exam) -> Iterator[Finding]:
    allowed = read_lines(ROOT / "images.txt")
    known = "|".join(sorted({image.split(":")[0] for image in allowed}))
    used = {}
    for path, number, line in lines(scenario):
        found = re.findall(r"""(?:\bimage:\s*|--image[= ]|^FROM\s+)["']?([^\s"'#,}\]]+)""", line)
        found += re.findall(rf"\b(?<![/.-])((?:{known}):\w[\w.-]*)", line)
        used |= {(path, number, image.rstrip(".")): line for image in found}
    for path, text in scenario.texts():
        for node, name, arguments in bash.commands(bash.parse(text)) if path.suffix == ".sh" else ():
            words = [bash.literal(a) or "" for a in arguments]
            if name == "kubectl" and "set image" in " ".join(words):
                line = "\n".join(text.splitlines()[node.start_point.row : node.end_point.row + 1])
                for word in words[words.index("image") + 1 :]:
                    if "=" in word and not word.startswith("-"):
                        used[path, bash.line(node), word.split("=", 1)[1]] = line
    for (path, number, image), line in used.items():
        if image in allowed or re.search(r"[${]|^localhost/", image) or "lint: broken image" in line:
            continue
        yield error(path, f"the image '{image}' is not in images.txt", number)


def hosts(scenario: Scenario, exam: Exam) -> Iterator[Finding]:
    for path, text in scenario.texts():
        for number, host in opened(text):
            if not host.endswith(".localhost"):
                yield error(path, f"the host '{host}' must end with .localhost, or nobody can open it", number)
            elif scenario.namespace not in host:
                yield error(path, f"the host '{host}' must contain the namespace '{scenario.namespace}'", number)


def opened(text: str) -> Iterator[tuple[int, str]]:
    """The hosts under which a file opens something to the outside, with their lines."""
    found = [r"""--rule[= ]["']?([^/"'=\s]+)/"""]
    if "kind: Ingress" in text:
        found += [r"""\bhost:\s*["']?([\w.-]+)"""]
    if "gateway.networking.k8s.io/" in text:  # a list in one line, or in one line each
        found += [r"\bhostnames?:[ \t]*([^\s#][^#\n]*)", r"\bhostnames:[ \t]*\n((?:[ \t]*- .*\n?)+)"]
    for match in (m for pattern in found for m in re.finditer(pattern, text, re.MULTILINE)):
        for name in re.finditer(r"[\w*][\w.*-]*", match[1]):
            yield text.count("\n", 0, match.start(1) + name.start()) + 1, name[0]


def checks(scenario: Scenario, exam: Exam) -> Iterator[Finding]:
    path = scenario.path / "check.sh"
    try:
        if not 4 <= scenario.points <= 10:
            yield error(path, f"{scenario.points} points. A scenario has 4 to 10")
    except Problem as problem:
        yield error(path, problem.text, problem.line)
    for node in bash.walk(bash.parse(path.read_text())):
        if node.type == "array":
            yield error(path, "an array does not reach a check. Use a plain variable", bash.line(node))
        if node.type == "negated_command" and not is_condition(node):
            yield error(path, "Bash ignores the result of a plain '!'. Use must_fail", bash.line(node))


def is_condition(node) -> bool:
    if node.parent.type in ("list", "pipeline"):
        return True
    return any(n.id == node.id for n in node.parent.children_by_field_name("condition"))


def scripts(scenario: Scenario, exam: Exam) -> Iterator[Finding]:
    for path in sorted(scenario.path.glob("*.sh")):
        better = (
            "checks wait by themselves, or longer with WITHIN=30 check ..."
            if path.name == "check.sh"
            else "use kubectl wait, kubectl rollout status, or a loop until something is true"
        )
        for node, name, _ in bash.commands(bash.parse(path.read_text())):
            if name == "sleep" and not (path.name != "check.sh" and bash.in_loop(node)):
                yield error(path, f"no 'sleep': {better}", bash.line(node))


def mentioned(scenario: Scenario, exam: Exam) -> Iterator[Finding]:
    """Warns about names and values that a learner could not know."""
    path = scenario.path / "check.sh"
    text = path.read_text()
    readable = [t for p, t in scenario.texts() if p.name.startswith(("question", "setup")) or "files" in p.parts]
    known = "\n".join(readable).lower()
    for node, name, arguments in bash.commands(bash.parse(text)):
        words = [bash.literal(a) for a in arguments]
        while name in ("check", "prints", "must_fail"):
            words = words[{"check": 2, "prints": 1, "must_fail": 0}[name] :]
            name, words = (words[0], words[1:]) if words else (None, [])
        source = "\n".join(text.splitlines()[node.start_point.row : node.end_point.row + 1])
        if "lint: not in the question" in source:
            continue
        for word in expected(name, words):
            number = [w for w, n in NUMBERS.items() if str(n) == word]
            if word.lower() in known or any(w in known for w in number):
                continue
            yield Finding(path, bash.line(node), "warning", f"'{word}' is in neither the question nor the setup")


def expected(name: str | None, words: list[str | None]) -> list[str]:
    """The names and values that a command in check.sh expects."""
    if name == "ready" and words and words[0]:
        return [words[0].split("/")[-1]]
    if name == "field" and len(words) == 3:
        value = "" if (words[2] or "").lower() in ("", "true", "false") else words[2]
        return [*([words[0].split("/")[-1]] if words[0] else []), *re.findall(r"\w[\w.-]*", value)]
    if name == "kubectl" and words[:1] == ["get"]:
        plain, skip = [], False
        for word in words[1:]:
            if not skip and word and not word.startswith("-"):
                plain.append(word)
            skip = word in FLAGS_WITH_VALUE
        return [w.split("/")[-1] for w in plain if "/" in w] if "/" in "".join(plain[:1]) else plain[1:]
    return []


def shellcheck(paths: list[Path]) -> list[Finding]:
    if not paths:
        return []
    command = ["shellcheck", "-f", "json1", f"--rcfile={ROOT}/exams/.shellcheckrc", *map(str, paths)]
    done = subprocess.run(command, capture_output=True, text=True)
    if done.returncode > 1:
        raise Problem(f"shellcheck failed: {done.stderr.strip()}")
    found, syntax = [], {}
    for c in sorted(json.loads(done.stdout)["comments"], key=lambda c: (c["file"], c["line"], c["column"])):
        if c["level"] == "error" and c["code"] < 2000:
            syntax.setdefault(c["file"], []).append(c)
        elif c["code"] != 2251:  # a plain "!", see checks()
            level = "error" if c["level"] in ("error", "warning") else "warning"
            found.append(Finding(Path(c["file"]), c["line"], level, f"{c['message'].rstrip('.')} (SC{c['code']})"))
    for file, comments in syntax.items():
        # One mistake gives several comments: the first knows the line, and one that is not general knows the reason.
        told = next((c for c in comments if c["code"] not in (1072, 1073)), comments[0])
        found.append(error(Path(file), f"{told['message'].rstrip('.')} (SC{told['code']})", comments[0]["line"]))
    return found
