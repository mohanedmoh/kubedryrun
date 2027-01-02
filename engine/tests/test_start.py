import os
import subprocess
from datetime import UTC, datetime, timedelta

import pytest

from kubedryrun import Problem, start
from kubedryrun.hosts import Done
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


class ShellHost:
    """Runs the script here, with a crictl that fails as the file with the same name as the image says."""

    name = "tea01"

    def __init__(self, folder):
        self.folder = folder
        (folder / "crictl").write_text(
            '#!/bin/sh\n[ "$1" = pull ] || exit 1\necho "$2" >> "$0.tries"\n'
            'n=$(grep -cx "$2" "$0.tries")\nf="${0%/*}/$2.$n"\n[ -f "$f" ] || f="${0%/*}/$2"\n'
            '[ -f "$f" ] || exit 0\ncat "$f" >&2\nexit 1\n'
        )
        (folder / "sleep").write_text("#!/bin/sh\n")
        for tool in ("crictl", "sleep"):
            (folder / tool).chmod(0o755)

    def run(self, script, timeout):
        env = os.environ | {"PATH": f"{self.folder}:{os.environ['PATH']}"}
        done = subprocess.run(["bash", "-c", script], capture_output=True, text=True, env=env)
        return Done(done.returncode, done.stdout, done.stderr)

    def tries(self):
        return (self.folder / "crictl.tries").read_text().split()


def test_a_download_that_fails_once_is_not_a_problem(tmp_path):
    host = ShellHost(tmp_path)
    (tmp_path / "cup.1").write_text("connection reset by peer\n")
    start.pull(host, ["cup"])
    assert host.tries() == ["cup", "cup"]


def test_the_error_of_the_last_try_of_each_image_is_shown(tmp_path):
    host = ShellHost(tmp_path)
    (tmp_path / "cup").write_text("a log line\ncup: dial tcp: lookup example: no such host\n")
    (tmp_path / "cup.1").write_text("cup: an earlier error\n")
    (tmp_path / "pot.1").write_text("pot: an error that went away\n")
    with pytest.raises(Problem) as raised:
        start.pull(host, ["cup", "pot"])
    assert str(raised.value).splitlines()[2:] == ["cup: dial tcp: lookup example: no such host"]
    assert "could not be reached" in str(raised.value)
    assert host.tries().count("cup") == 3


def test_a_slow_download_gets_all_the_time_there_is(tmp_path):
    """Each try begins at zero, so three short ones would never end on a slow connection."""
    host = ShellHost(tmp_path)
    (tmp_path / "timeout").write_text('#!/bin/sh\necho "$1" >> "$0.limits"\nexit 124\n')
    (tmp_path / "timeout").chmod(0o755)
    with pytest.raises(Problem, match="cup: the download is too slow") as raised:
        start.pull(host, ["cup"])
    (limit,) = (tmp_path / "timeout.limits").read_text().split()
    assert int(limit) > 500
    assert "could not be reached" not in str(raised.value)


def test_an_image_that_is_not_there_is_not_asked_for_again(tmp_path):
    host = ShellHost(tmp_path)
    (tmp_path / "cup").write_text('level=fatal msg="rpc error: code = NotFound desc = failed to resolve: not found"\n')
    with pytest.raises(Problem, match="NotFound"):
        start.pull(host, ["cup"])
    assert host.tries() == ["cup"]
