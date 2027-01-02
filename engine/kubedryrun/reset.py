"""Puts a whole host, or a single scenario on it, back to the start."""

import re
import shlex
import time
from collections.abc import Callable, Iterable

from . import Problem, say
from .exams import Exam
from .hosts import NEW_HOME, Host, checksum, rebuild
from .scenarios import Scenario
from .snapshot import Name, baseline, checksums, differences, objects
from .start import start
from .steps import step
from .state import footprint, restore

PATIENCE = 60  # seconds that new objects may take to disappear
HEALS = 15  # seconds that the cluster may take to repair an object of its own

# Stops the Pods first, and only then deletes the namespaces. The other way round takes much longer:
# Pods get 30 seconds to stop, and Kubernetes only looks again some time after that.
DELETE = """
wait
while [ $SECONDS -lt 20 ]; do
  for space in "$@"; do
    kubectl -n "$space" delete deploy,sts,ds,rc,rs,job,cronjob,pod --all --wait=false &
  done >/dev/null 2>&1
  wait
  stopping=$(kubectl get pod -A -o json | jq -r '.items[].metadata
    | select(.deletionTimestamp or (.namespace | IN($ARGS.positional[]))) | .uid' --args "$@")
  [ -n "$stopping" ] || break
  for uid in $stopping; do crictl ps -q --label "io.kubernetes.pod.uid=$uid"; done | xargs -r crictl stop --timeout 0
  # A container that hangs while it starts is not in that list, and Kubernetes would wait minutes for it
  for process in $(pgrep -f '^runc init'); do
    for uid in $stopping; do grep -qsE "pod($uid|${uid//-/_})" /proc/$process/cgroup && kill -KILL $process; done
  done
  sleep 0.2
done
[ $# = 0 ] || kubectl delete namespace "$@" --wait=false
"""

# Containers can have programs with the same user ID, so only those of the node itself are stopped.
TIDY = f"""
pkill -u candidate --ns 1 --nslist pid
find /opt/course /tmp -mindepth 1 \\( -path '/opt/course/*' -o -user candidate \\) -delete
rm -rf /var/local-path-provisioner/*
{NEW_HOME}
"""


class Stuck(Problem):
    """A reset that would need more force than it may use by itself."""


def reset_host(exam: Exam, host: Host) -> str:
    """Removes everything that is new on a host. If that is not enough, builds a new cluster."""
    step(host.name, "Putting it back to its start")
    broken = host.name in exam.own_hosts and not restore(host)
    left = ["it does not start"] if broken else clear_host(host)
    if left:
        say(f"{host.name} cannot be cleaned ({left[0]}), so it is built again.")
        rebuild(exam, host)
    step(host.name, "Ready", ready=True)
    return "rebuilt" if left else "clean"


def clear_host(host: Host) -> list[str]:
    """Removes everything that is new. Returns what is different from the original cluster after that."""
    before, now = baseline(host), objects(host)
    delete(host, {name: item for name, item in now.items() if name not in before})
    begin = time.monotonic()
    while left := differences(before, checksums(objects(host))):
        waited = time.monotonic() - begin
        if waited > PATIENCE or (waited > HEALS and not any(text.startswith("new") for text in left)):
            return left
        time.sleep(0.3)
    images = 'podman rm -af; ids=$(podman images -aq); [ -z "$ids" ] || podman rmi -af'
    host.run(images, user="candidate")
    host.run(images)
    for node in host.nodes:
        host.run(TIDY, node=node)
    host.run("podman unshare true", user="candidate")  # its first call after that prints a warning
    return []


def reset_scenario(host: Host, scenario: Scenario, others: Iterable[str] = ()) -> list[str]:
    """Starts one scenario again and leaves the rest alone, also the tasks in the namespaces `others`.

    Returns new objects that belong to no task, for example something created in the wrong namespace.
    """
    clear_scenario(host, scenario.namespace)
    start(host, scenario)
    before = baseline(host)
    known = [scenario.namespace, *others]
    return [
        str(name)
        for name, item in objects(host).items()
        if name not in before and not any(belongs(name, item, space, before) for space in known)
    ]


def clear_scenario(host: Host, space: str) -> None:
    before = baseline(host)

    def left() -> dict[Name, dict]:
        return {name: item for name, item in objects(host).items() if belongs(name, item, space, before)}

    delete(host, left())
    if not gone(left, PATIENCE / 4):
        unblock(host, space, left())
        if not gone(left, PATIENCE):  # Kubernetes looks at the namespace again after 5, 15 and 35 seconds
            names = ", ".join(map(str, left()))
            raise Stuck(f"{names} cannot be removed from {host.name}. Look at it there, or build the host again.")
    host.do(f"rm -rf /opt/course/{space}")
    pattern = shlex.quote(rf"(^|[/.]){space}([-/:.]|$)")
    names = "podman images --format '{{.Repository}}:{{.Tag}}'"
    host.run(f"{names} | grep -E {pattern} | xargs -r podman rmi -f", user="candidate")


def belongs(name: Name, item: dict, space: str, before: dict[Name, str]) -> bool:
    """Whether an object is part of the scenario with this namespace.

    Outside its namespace, the names of a scenario start with it, also those of other namespaces. An object of the
    original cluster never belongs to one, not even the role "admin" to the namespace "admin".
    """
    if name in before:
        return False
    if name.namespace and Name("", "Namespace", "", name.namespace) not in before:
        return inside(name.namespace, space)
    if inside((item.get("spec", {}).get("claimRef") or {}).get("namespace", ""), space):
        return True
    return bool(re.search(rf"(^|\.){re.escape(space)}([-.:]|$)", name.name))


def inside(namespace: str, space: str) -> bool:
    """A scenario may have more namespaces than one, if their names start with its own, such as "tea-guests"."""
    return f"{namespace}-".startswith(f"{space}-")


def footprints(host: Host, scenarios: Iterable[Scenario]) -> dict[str, str]:
    """A checksum of everything that belongs to each scenario. It changes as soon as a learner does something."""
    scenarios = list(scenarios)
    if any(scenario.own_cluster for scenario in scenarios):  # then it is the only one
        return {scenario.name: footprint(host) for scenario in scenarios}
    before, now = baseline(host), objects(host)
    sums = checksums(now)
    files = host.do("cd /opt/course; find . -type f -exec sha256sum {} +; find .").splitlines()
    images = host.run("podman images --format '{{.Repository}}:{{.Tag}} {{.ID}}'", user="candidate").out.splitlines()
    found = {}
    for scenario in scenarios:
        space = scenario.namespace
        parts = [f"{name} {sums[name]}" for name, item in now.items() if belongs(name, item, space, before)]
        parts += [line for line in files if re.search(rf"\./{space}(/|$)", line)]
        parts += [line for line in images if re.search(rf"[/.]{space}[-/:.]", line)]
        found[scenario.name] = checksum(sorted(parts))
    return found


def delete(host: Host, things: dict[Name, dict]) -> None:
    spaces = [name.name for name in things if name.kind == "Namespace" and not name.group]
    groups: dict[tuple[str, str], list[str]] = {}
    for name, item in things.items():
        if name.name in spaces and name.kind == "Namespace" or name.namespace in spaces:
            continue
        # The cluster made this volume for a claim and removes it by itself, together with its files
        made = "pv.kubernetes.io/provisioned-by" in item["metadata"].get("annotations", {})
        if made and item["spec"].get("persistentVolumeReclaimPolicy") != "Retain":
            continue
        groups.setdefault((name.type, name.namespace), []).append(name.name)
    lines = [
        f"kubectl delete {type} {shlex.join(names)} {f'-n {space}' if space else ''} --ignore-not-found --wait=false &"
        for (type, space), names in groups.items()
    ]
    if things:
        host.run("\n".join([*lines, f"set -- {' '.join(spaces)}", DELETE]), timeout=90)


def gone(left: Callable[[], dict], within: float) -> bool:
    end = time.monotonic() + within
    while left():
        if time.monotonic() > end:
            return False
        time.sleep(0.3)
    return True


def unblock(host: Host, space: str, things: dict[Name, dict]) -> None:
    """Kubernetes cannot finish deleting a namespace while a part of it waits for someone, or metrics-server is down."""
    host.answers(within=PATIENCE)
    clear = """--type=merge -p '{"metadata":{"finalizers":null}}'"""
    blocked = [n for n, item in things.items() if inside(n.namespace, space) and item["metadata"].get("finalizers")]
    host.run("\n".join(f"kubectl -n {n.namespace} patch {n.type} {shlex.quote(n.name)} {clear}" for n in blocked))
