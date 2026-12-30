"""Every rule gets one scenario that breaks only that rule."""

import pytest

from kubedryrun import cli, exams as exams_module, lint as lint_module
from kubedryrun.lint import lint

BOIL, POUR, SERVE = "demo/kettle/boil-water", "demo/kettle/pour-water", "demo/cups/serve-tea"
ROUTE = """kubectl apply -f - <<END
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
"""


@pytest.fixture
def findings(exams):
    return lambda *names: [str(f).removeprefix(f"{exams}/") for f in lint(list(names), exams)]


@pytest.fixture
def add(exams):
    def add_text(path, text):
        file = exams / path
        file.parent.mkdir(exist_ok=True)
        file.write_text((file.read_text() if file.exists() else "") + text)

    return add_text


def test_good_scenarios_have_no_findings(findings):
    assert findings() == []


@pytest.mark.parametrize(
    "path, text, expected",
    [
        (f"{BOIL}/setup.yml", "a: b\n", f"{BOIL}/setup.yml: error: unknown file. Did you mean 'setup.yaml'?"),
        (f"{BOIL}/notes.txt", "x\n", f"{BOIL}/notes.txt: error: unknown file. Allowed are: "),
        (f"{BOIL}/check.sh", "check 1 'x' echo \"$a\"\n", f"{BOIL}/check.sh:3: error: a is referenced but not assigned"),
        (f"{BOIL}/solution.sh", "if true\n", f"{BOIL}/solution.sh:2: error: "),
        (f"{BOIL}/check.sh", "if true; then check 1 'x' true; fi\n", f"{BOIL}/check.sh:3: error: A check must stand on its own"),
        (f"{BOIL}/check.sh", "f() {\n  ! true\n}\ncheck 1 'x' f\n", f"{BOIL}/check.sh:4: error: Bash ignores the result of a plain '!'"),
        (f"{BOIL}/check.sh", "sleep 5\n", f"{BOIL}/check.sh:3: error: no 'sleep': checks wait by themselves"),
        (f"{BOIL}/solution.sh", "sleep 5\n", f"{BOIL}/solution.sh:2: error: no 'sleep': "),
        (f"{BOIL}/check.sh", "until kubectl top pod a; do sleep 1; done\n", f"{BOIL}/check.sh:3: error: no 'sleep': "),
        (f"{BOIL}/check.sh", "names=(a b)\ncheck 1 'x' echo \"${names[@]}\"\n", f"{BOIL}/check.sh:3: error: an array does not reach a check"),
        (f"{SERVE}/setup.yaml", "# image: nginx\n", f"{SERVE}/setup.yaml:10: error: the image 'nginx' is not in images.txt"),
        (f"{BOIL}/solution.sh", "kubectl run a --image=nginx:0.1\n", f"{BOIL}/solution.sh:2: error: the image 'nginx:0.1' is not in images.txt"),
        (f"{BOIL}/solution.sh", "kubectl set image deploy/a c=caddy:2\n", f"{BOIL}/solution.sh:2: error: the image 'caddy:2' is not in images.txt"),
        (f"{BOIL}/question.md", "Use `nginx:0.2`.\n", f"{BOIL}/question.md:2: error: the image 'nginx:0.2' is not in images.txt"),
        (f"{BOIL}/files/Dockerfile", "FROM golang:1\n", f"{BOIL}/files/Dockerfile:1: error: the image 'golang:1' is not in images.txt"),
        (f"{BOIL}/check.sh", "check 7 'x' true\n", f"{BOIL}/check.sh: error: 11 points. A scenario has 4 to 10"),
        (f"{BOIL}/setup.sh", "kubectl create ingress i --rule='tea.localhost/*=a:80'\n", f"{BOIL}/setup.sh:1: error: the host 'tea.localhost' must contain the namespace 'kettle'"),
        (f"{BOIL}/setup.sh", "kubectl create ingress i --rule='kettle.example.com/*=a:80'\n", f"{BOIL}/setup.sh:1: error: the host 'kettle.example.com' must end with .localhost"),
        (f"{BOIL}/setup.sh", ROUTE + "  hostnames: [tea.localhost]\nEND\n", f"{BOIL}/setup.sh:4: error: the host 'tea.localhost' must contain the namespace 'kettle'"),
        (f"{BOIL}/setup.sh", ROUTE + "  hostnames:\n  - kettle.localhost\n  - 'kettle.example.com'\nEND\n", f"{BOIL}/setup.sh:6: error: the host 'kettle.example.com' must end with .localhost"),
        (f"{BOIL}/check.sh", "check 1 'x' field cm/water '{.data.colour}' blue\n", f"{BOIL}/check.sh:3: warning: 'blue' is in neither the question nor the setup"),
        (f"{BOIL}/check.sh", "check 1 'x' kubectl get cm milk\n", f"{BOIL}/check.sh:3: warning: 'milk' is in neither the question nor the setup"),
        (f"{BOIL}/check.sh", "check 1 'x' ready pod/cooker\n", f"{BOIL}/check.sh:3: warning: 'cooker' is in neither the question nor the setup"),
    ],
)  # fmt: skip
def test_each_rule(findings, add, path, text, expected):
    add(path, text)
    found = findings()
    assert len(found) == 1, found
    assert found[0].startswith(expected)


@pytest.mark.parametrize(
    "path, old, new, expected",
    [
        (f"{BOIL}/meta.yaml", "[heating]", "[serving]", f"{BOIL}/meta.yaml: error: the first skill, 'serving', belongs to the domain 'cups'"),
        (f"{BOIL}/meta.yaml", "[https://kubernetes.io/docs/", "[https://example.com/", f"{BOIL}/meta.yaml: error: https://example.com/concepts/configuration/configmap/ is not allowed in this exam"),
        (f"{BOIL}/meta.yaml", "minutes: 3", "minute: 3", f"{BOIL}/meta.yaml:4: error: unknown key 'minute'"),
        (f"{BOIL}/check.sh", "check 3", "check 1", f"{BOIL}/check.sh: error: 2 points. A scenario has 4 to 10"),
    ],
)  # fmt: skip
def test_each_rule_for_changed_text(findings, change, path, old, new, expected):
    change(path, old, new)
    found = findings()
    assert len(found) == 1, found
    assert found[0].startswith(expected)


def test_a_missing_file(findings, exams):
    (exams / BOIL / "question.md").unlink()
    assert findings() == [f"{BOIL}: error: question.md is missing"]


def test_the_source_of_a_question_must_be_in_the_notice(findings, change, tmp_path, monkeypatch):
    """Otherwise its author gets no credit."""
    (tmp_path / "NOTICE").write_text("Tea tasks by Ann Otter, MIT License\nhttps://example.com/tea-tasks\n")
    monkeypatch.setattr(lint_module, "NOTICE", tmp_path / "NOTICE")
    change(f"{BOIL}/meta.yaml", "minutes: 3", "minutes: 3\nbased_on: [https://example.com/tea-tasks]")
    assert findings() == []
    change(f"{BOIL}/meta.yaml", "tea-tasks", "tea")
    assert findings() == [
        f"{BOIL}/meta.yaml: error: https://example.com/tea is not in NOTICE. Add it there, with its author and its licence"
    ]
    change(f"{BOIL}/meta.yaml", "https://example.com/tea", "MIT")  # a word of NOTICE
    assert findings() == [f"{BOIL}/meta.yaml: error: based_on needs links that start with https://, and MIT is none"]


@pytest.mark.parametrize("namespace", ["pouring", "pour", "pouring-tea"])
def test_a_namespace_that_is_part_of_another_one(findings, exams, namespace):
    for file in (exams / BOIL).iterdir():
        file.write_text(file.read_text().replace("kettle", namespace))
    assert findings("boil-water") == [
        f"{BOIL}/meta.yaml: error: the namespace '{namespace}' and 'pouring' of pour-water must not contain each other"
    ]


def test_a_node_port_used_twice(findings, add):
    add(f"{BOIL}/solution.sh", "kubectl create service nodeport a --tcp=80 --node-port=30111\n")
    add(f"{POUR}/question.md", "Use the NodePort `30111`.\n")
    assert findings("pour-water") == [f"{POUR}/question.md:2: error: the node port 30111 is already used by boil-water"]


def test_a_name_used_twice(findings, exams):
    (exams / SERVE).rename(exams / "demo/cups/boil-water")
    found = findings("boil-water")
    assert any("error: there is another scenario with this name" in f for f in found), found


@pytest.mark.parametrize(
    "path, text",
    [
        (f"{BOIL}/solution.sh", "kubectl run a --image=nginx:0.1 # lint: broken image\n"),
        (f"{BOIL}/solution.sh", 'kubectl run a --image="$image"\n'.replace("$image", "$HOME")),
        (f"{BOIL}/check.sh", "check 1 'x' field cm/water '{.data.colour}' blue # lint: not in the question\n"),
        (f"{BOIL}/check.sh", "check 1 'x' field cm/water '{.data.boils}' true\n"),
        (f"{BOIL}/check.sh", "check 1 'x' field cm/water '{.status.conditions[0].status}' True\n"),
        (f"{BOIL}/setup.sh", ROUTE + "  hostnames: [kettle.localhost, tea.kettle.localhost]\nEND\n"),
        (f"{BOIL}/check.sh", "f() { if ! true; then return 1; fi; }\ncheck 1 'x' f\n"),
        (f"{BOIL}/check.sh", "f() { must_fail kubectl exec a -- sleep 5; }\ncheck 1 'x' f\n"),
        (f"{BOIL}/setup.sh", "kubectl create deployment a --image=nginx:1.29-alpine -- sleep 3600\n"),
        (f"{BOIL}/setup.sh", "until kubectl top pod a; do sleep 1; done\n"),
    ],
)
def test_what_is_allowed(findings, add, path, text):
    add(path, text)
    assert findings() == []


def test_errors_give_exit_code_1_and_warnings_do_not(exams, add, monkeypatch, capsys):
    monkeypatch.setattr(exams_module, "EXAMS", exams)
    assert cli.main(["lint"]) == 0
    assert "3 scenarios, no problems" in capsys.readouterr().out
    add(f"{BOIL}/check.sh", "check 1 'x' kubectl get cm milk\n")
    assert cli.main(["lint", "boil-water"]) == 0
    assert "warning: 'milk'" in capsys.readouterr().out
    add(f"{BOIL}/check.sh", "sleep 1\n")
    assert cli.main(["lint", "boil-water"]) == 1
    assert "1 scenario, 1 error, 1 warning" in capsys.readouterr().out
