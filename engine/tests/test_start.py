from datetime import UTC, datetime, timedelta

import pytest

from kubedryrun import Problem, start
from kubedryrun.scenarios import find


def pod(state, ready=False, phase="Running", **status):
    return {
        "kind": "Pod",
        "metadata": {"name": "cup"},
        "status": {
            "phase": phase,
            "conditions": [{"type": "Ready", "status": str(ready)}],
            "containerStatuses": [{"state": state}],
            **status,
        },
    }


def deployment(**status):
    return {"kind": "Deployment", "metadata": {"name": "web", "generation": 2}, "spec": {"replicas": 2}, "status": status}


def held_up(*before):
    """The container has to wait for those that run before it."""
    return pod({"waiting": {"reason": "PodInitializing"}}, phase="Pending", initContainerStatuses=[{"state": s} for s in before])


def running_for(seconds):
    return {"running": {"startedAt": f"{datetime.now(UTC) - timedelta(seconds=seconds):%Y-%m-%dT%H:%M:%SZ}"}}


RUNNING, DONE = {"running": {}}, {"terminated": {"reason": "Completed"}}
CREATING, CRASHED = {"waiting": {"reason": "ContainerCreating"}}, {"waiting": {"reason": "CrashLoopBackOff"}}
NO_NODE = {"kind": "Pod", "metadata": {"name": "cup"}, "status": {"phase": "Pending", "conditions": [{"type": "PodScheduled", "status": "False"}]}}


@pytest.mark.parametrize(
    "item, broken, waits_for",
    [
        (pod(RUNNING, ready=True), False, None),
        (pod(RUNNING), False, "Pod cup is not ready"),
        (pod(DONE, phase="Succeeded"), False, None),
        (pod(CRASHED), False, "Pod cup is not ready (CrashLoopBackOff)"),
        (pod(CRASHED), True, None),
        (pod(CREATING), True, "Pod cup is still starting"),
        (NO_NODE, True, None),
        (held_up(CRASHED), True, None),
        (held_up({"terminated": {"exitCode": 1}}), True, None),
        (held_up(CRASHED), False, "Pod cup is not ready (PodInitializing)"),
        (held_up({"terminated": {"exitCode": 0}}, {"waiting": {"reason": "PodInitializing"}}), True, "Pod cup is still starting"),
        (held_up({}), True, "Pod cup is still starting"),
        (deployment(observedGeneration=2, replicas=2, updatedReplicas=2, readyReplicas=2), False, None),
        (deployment(observedGeneration=1, replicas=2, updatedReplicas=2, readyReplicas=2), False, "Deployment web is not ready"),
        (deployment(observedGeneration=2, replicas=2, updatedReplicas=2, readyReplicas=1), False, "Deployment web is not ready"),
        (deployment(observedGeneration=2, replicas=2, updatedReplicas=2), True, None),
        (deployment(observedGeneration=2, replicas=3, updatedReplicas=1), True, None),  # an update that is stuck
        (deployment(observedGeneration=2), True, "Deployment web is still starting"),
        (deployment(observedGeneration=2, conditions=[{"type": "ReplicaFailure", "status": "True"}]), True, None),
    ],
)
def test_when_a_setup_has_settled(item, broken, waits_for):
    assert start.waits_for(item, broken) == waits_for


def test_a_pod_without_a_probe_must_run_for_a_moment():
    """Kubernetes calls it ready as soon as it runs, even if it crashes right after that."""
    fresh, old = running_for(0), running_for(5)
    assert start.waits_for(pod(fresh, ready=True), False) == "Pod cup has only just started"
    assert start.waits_for(pod(old, ready=True), False) is None
    probed = pod(fresh, ready=True) | {"spec": {"containers": [{"readinessProbe": {}}]}}
    assert start.waits_for(probed, False) is None


def test_a_pod_may_be_held_up_by_an_init_container_that_never_ends():
    assert start.waits_for(held_up(running_for(0)), True) == "Pod cup is still starting"
    assert start.waits_for(held_up(running_for(5)), True) is None


class FakeHost:
    name = "tea01"

    def __init__(self, policies):
        self.policies = policies

    def note(self, name):
        return self.policies


def test_scenarios_with_network_policies_need_a_cluster_that_enforces_them(exams):
    (exams / "demo/kettle/boil-water/question.md").write_text("Create a NetworkPolicy.")
    boil, pour = find("boil-water", exams), find("pour-water", exams)
    with pytest.raises(Problem, match="NetworkPolicies do nothing on this machine"):
        start.check_policies(FakeHost("no"), boil)
    start.check_policies(FakeHost("yes"), boil)
    start.check_policies(FakeHost("no"), pour)


def test_only_approved_images_are_pulled(exams):
    assert start.images(find("serve-tea", exams)) == ["busybox:1.37"]
    assert start.images(find("boil-water", exams)) == []
