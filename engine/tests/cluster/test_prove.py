"""Tests the tester: a bad scenario must be rejected, and for the right reason."""

import pytest

from kubedryrun import prove as proving, reset
from kubedryrun.grade import grade
from kubedryrun.prove import prove
from kubedryrun.scenarios import find

BOIL, POUR, SERVE = "demo/kettle/boil-water", "demo/kettle/pour-water", "demo/cups/serve-tea"


@pytest.fixture
def steps(exam, host, exams, monkeypatch):
    """Changes a scenario, and proves it. Gives the steps as (ok, name, text)."""
    monkeypatch.setattr(proving, "SOLUTION", 3)
    monkeypatch.setattr(proving, "WRONG", 1)

    def prove_changed(path, **files):
        for name, text in files.items():
            (exams / path / f"{name.replace('_', '-')}.sh").write_text(text)
        return [(step.ok, step.name, step.text) for step in prove(exam, host, find(path, exams))]

    return prove_changed


def test_a_good_scenario_passes_every_step(steps):
    assert steps(BOIL) == [
        (True, "untouched cluster", "0 of 4 points"),
        (True, "solution.sh", "4 of 4 points"),
        (True, "wrong-lukewarm.sh", "1 of 4 points"),
        (True, "cluster is clean again", ""),
    ]


def test_a_check_that_passes_before_any_work_is_rejected(steps):
    found = steps(BOIL, check='check 3 "The namespace exists" kubectl get namespace kettle\ncheck 1 "Water" kubectl get cm water\n')
    assert found[0] == (False, "untouched cluster", '3 of 4 points. These checks pass before any work: "The namespace exists"')


def test_it_is_also_rejected_if_a_starting_pod_would_hide_it(steps):
    found = steps(SERVE, check='check 2 "The pot is ready" ready pod/pot\ncheck 2 "The cup is ready" ready pod/cup\n')
    assert found[0] == (False, "untouched cluster", '2 of 4 points. These checks pass before any work: "The pot is ready"')


def test_a_solution_that_is_only_almost_right_is_rejected(steps):
    found = steps(
        BOIL,
        solution="kubectl -n kettle create quota water --hard=requests.memory=2G\n",
        check="check 4 'The quota is 2Gi' field quota/water '{.spec.hard.requests\\.memory}' 2Gi\n",
    )
    ok, name, text = found[1]
    assert (ok, name) == (False, "solution.sh")
    assert text.startswith("0 of 4 points") and "expected 2Gi, found 2G" in text


def test_a_wrong_answer_with_full_points_is_rejected(steps):
    found = steps(BOIL, wrong_none="kubectl -n kettle create cm water --from-literal=temperature=100\n")
    assert (False, "wrong-none.sh", "4 of 4 points, but a wrong answer must lose points") in found


def test_a_wrong_answer_that_does_not_run_is_rejected(steps):
    found = steps(BOIL, wrong_typo="kubectl -n kettle create cm\n")
    ok, _, text = next(step for step in found if step[1] == "wrong-typo.sh")
    assert not ok and text.startswith("stopped: ")


def test_an_object_outside_the_namespace_needs_the_right_name(steps):
    found = steps(BOIL, solution="kubectl -n kettle create cm water --from-literal=temperature=100\nkubectl create clusterrole reader --verb=get --resource=pods\n")
    assert found[1] == (False, "solution.sh", "ClusterRole reader is outside the namespace, so its name must start with 'kettle'")


def test_a_wrong_answer_may_use_the_wrong_namespace(steps):
    """That is what learners do, and a reset removes it before the next answer."""
    found = steps(BOIL, wrong_default="kubectl create cm water --from-literal=temperature=100\n")
    assert (True, "wrong-default.sh", "0 of 4 points") in found
    assert found[-1] == (True, "cluster is clean again", "")


def test_a_change_to_the_cluster_itself_is_rejected(host, steps):
    try:
        found = steps(BOIL, solution="kubectl -n kettle create cm water --from-literal=temperature=100\nkubectl label node --all kettle=hot\n")
        assert found[1] == (False, "solution.sh", "changed an object of the cluster itself: Node kubedryrun-tea01-control-plane")
        assert len(found) == 2  # nothing after this could be trusted
    finally:
        host.do("kubectl label node --all kettle-")


def test_a_cluster_that_cannot_be_cleaned_between_two_answers_ends_the_proof(steps, monkeypatch):
    monkeypatch.setattr(proving, "clear_host", lambda host: ["new Namespace kettle"])
    assert steps(BOIL)[1:] == [
        (True, "solution.sh", "4 of 4 points"),
        (False, "cluster is clean again", "new Namespace kettle"),
    ]


def test_a_stopped_api_server_gives_no_score(host, demo):
    boil = demo("boil-water")
    assert reset.clear_host(host) == []
    manifest = "/etc/kubernetes/manifests/kube-apiserver.yaml"
    host.do(f"mv {manifest} /root/; while kubectl get --raw=/readyz >/dev/null 2>&1; do sleep 0.3; done")
    try:
        result = grade(host, boil, wait=0)
    finally:
        host.do(f"mv /root/kube-apiserver.yaml {manifest}")
        assert host.answers()
    assert (result.problem, result.results) == ("tea01 does not answer", [])


def test_all_scenarios_work_next_to_each_other(exam, host, demo):
    scenarios = [demo("boil-water"), demo("pour-water"), demo("serve-tea")]
    assert [(step.ok, step.name, step.text) for step in proving.together(exam, host, scenarios)] == [
        (True, "untouched cluster", "0 of 13 points"),
        (True, "all solutions", "13 of 13 points"),
        (True, "after a restart", "13 of 13 points"),
        (True, "reset boil-water", "0 of 4 points, the others keep theirs"),
        (True, "reset pour-water", "0 of 4 points, the others keep theirs"),
        (True, "reset serve-tea", "0 of 5 points, the others keep theirs"),
        (True, "cluster is clean again", ""),
    ]


def test_a_task_that_a_restart_spoils_is_rejected(exam, host, exams):
    """An exam goes on after the computer has started again. The water is only in a container, and the cup counts restarts."""
    (exams / POUR / "setup.sh").write_text("kubectl run can --image=busybox:1.37 -- sleep infinity\n"
        "kubectl wait pod can --for=condition=Ready --timeout=60s\nkubectl exec can -- touch /tmp/water\n")  # fmt: skip
    (exams / POUR / "solution.sh").write_text("kubectl -n pouring exec can -- ls /tmp/water > /opt/course/pouring/litres.txt\n")
    (exams / SERVE / "check.sh").write_text("check 5 'The cup is new' field pod/cup '{.status.containerStatuses[0].restartCount}' 0\n")
    found = []
    for step in proving.together(exam, host, [find(path, exams) for path in (POUR, SERVE)]):
        found.append((step.ok, step.name, step.text.split("\n")[0].split(":")[0]))
        if step.name == "after a restart":
            break
    assert found == [
        (True, "untouched cluster", "0 of 9 points"),
        (False, "pour-water", "stopped"),
        (False, "all solutions", "5 of 9 points"),
        (False, "after a restart", "0 of 9 points"),
    ]
