"""Brings a scenario to its starting state."""

import json
import time
from datetime import UTC, datetime
from pathlib import Path

from . import ROOT, Problem
from .data import read_lines
from .hosts import Done, Host, explain_download
from .scenarios import Scenario

SETTLES = 90  # seconds that the Pods of a setup may take to get ready
MINUTES = {120: "two", 300: "five", 600: "ten"}

# All images at once. A failed download is tried again, unless the image does not exist. Only the error of the last
# try is printed. Each try begins at zero, so a slow one gets all the time that is left.
PULL = """
pull() {
  for wait in 0 5 15; do
    sleep $wait
    left=$((570 - SECONDS))
    [ $left -gt 0 ] || break
    error=$(timeout $left crictl pull "$1" 2>&1 >/dev/null) && return
    [ $? != 124 ] || { error="$1: the download is too slow. It was not done after nine minutes"; break; }
    [[ $error != *"code = NotFound"* ]] || break
  done
  echo "${error##*$'\\n'}" >&2
  return 1
}
for image in "$@"; do (crictl inspecti -q "$image" >/dev/null 2>&1 || pull "$image") & done
failed=0
for job in $(jobs -p); do wait "$job" || failed=1; done
exit $failed
"""


def start(host: Host, scenario: Scenario) -> None:
    """The namespace and the folder /opt/course/<namespace> are there before the setup runs."""
    check_policies(host, scenario)
    pull(host, images(scenario))
    space = scenario.namespace
    if (file := scenario.path / "prepare.sh").is_file():
        script(host, file, timeout=600)
    host.do(f"""
        set -e
        kubectl create namespace {space}
        install -d -o candidate -g candidate /opt/course/{space}
        # A Pod can only be created once this account is there
        until kubectl -n {space} get serviceaccount default 2>/dev/null; do sleep 0.1; done""")
    if (files := scenario.path / "files").is_dir():
        host.send(files, f"/opt/course/{space}")
    for name in ("setup.yaml", "setup.sh"):
        file = scenario.path / name
        if not file.is_file():
            continue
        if name == "setup.yaml":
            done = host.run("kubectl apply -f -", namespace=space, stdin=file.read_text())
            if done.code:
                raise Problem(done.reason, file)
        else:
            script(host, file, timeout=120, namespace=space)
        if name == "setup.yaml" and scenario.own_cluster:
            settle(host, scenario)  # now, because after setup.sh there may be no API server to ask
    if not scenario.own_cluster:
        settle(host, scenario)


def script(host: Host, file: Path, timeout: int, **options) -> None:
    done = host.run("set -eo pipefail\n" + file.read_text(), timeout=timeout, **options)
    if done.code:
        raise Problem(why(done, timeout), file)


def why(done: Done, timeout: int) -> str:
    return done.reason if done.code != 124 else f"took longer than {MINUTES[timeout]} minutes"


def check_policies(host: Host, scenario: Scenario) -> None:
    """On some machines a NetworkPolicy silently does nothing. That would give wrong scores."""
    needed = any("networkpolic" in text.lower() for _, text in scenario.texts())
    if needed and host.note("policies") == "no":
        raise Problem(
            f"{scenario.name}: NetworkPolicies do nothing on this machine, so this scenario cannot be graded here. "
            "Its Linux kernel lacks something that they need."
        )


def images(scenario: Scenario) -> list[str]:
    """The approved images that a scenario mentions."""
    text = "\n".join(text for _, text in scenario.texts())
    return [image for image in read_lines(ROOT / "images.txt") if image in text]


def pull(host: Host, images: list[str]) -> None:
    """Done before the setup, so a slow download cannot make a check fail."""
    if images:
        done = host.run(f"set -- {' '.join(images)}\n{PULL}", timeout=600)
        if done.code:
            raise Problem(f"{host.name}: an image could not be downloaded.\n{explain_download(why(done, 600))}")


def settle(host: Host, scenario: Scenario) -> None:
    """Waits until the setup has finished starting. Until then a check could fail only because of that."""
    end = time.monotonic() + SETTLES
    while True:
        found = json.loads(host.do(f"kubectl -n {scenario.namespace} get deploy,sts,ds,pod -o json"))["items"]
        waiting = next(filter(None, (waits_for(item, scenario.starts_broken) for item in found)), None)
        if not waiting:
            return
        if time.monotonic() > end:
            hint = "" if scenario.starts_broken else ". If that is on purpose, set starts_broken: true in meta.yaml"
            raise Problem(f"{waiting}, {SETTLES} seconds after the setup{hint}", scenario.path)
        time.sleep(0.5)


def waits_for(item: dict, broken: bool) -> str | None:
    """What is not finished yet about an object. If something is broken on purpose, only the start counts."""
    status, what = item.get("status", {}), f"{item['kind']} {item['metadata']['name']}"
    conditions = {c["type"]: c["status"] for c in status.get("conditions", [])}

    if item["kind"] == "Pod":
        containers = status.get("containerStatuses", [])
        states = [c["state"].get("waiting", {}).get("reason") for c in containers]
        if status.get("phase") == "Succeeded":
            return None
        if conditions.get("Ready") == "True":
            # Without a probe, a container counts as ready as soon as it runs, even if it is about to crash
            probed = all("readinessProbe" in c for c in item.get("spec", {}).get("containers", [{}]))
            fresh = any(age(c["state"].get("running", {}).get("startedAt")) < 3 for c in containers)
            return f"{what} has only just started" if fresh and not probed else None
        if not broken:
            reason = next(filter(None, states), None)
            return f"{what} is not ready" + (f" ({reason})" if reason else "")
        begun = states and not {"ContainerCreating", "PodInitializing"} & set(states)
        begun = begun or any(holds_up(c["state"]) for c in status.get("initContainerStatuses", []))
        return None if begun or conditions.get("PodScheduled") == "False" else f"{what} is still starting"

    if item["kind"] == "DaemonSet":
        wanted, there = status.get("desiredNumberScheduled", 0), status.get("currentNumberScheduled", 0)
        ready = status.get("numberReady")
    else:
        wanted, there = item["spec"].get("replicas", 1), status.get("replicas", 0)
        ready = min(status.get("readyReplicas", 0), status.get("updatedReplicas", 0))
    seen = status.get("observedGeneration") == item["metadata"]["generation"]
    if broken:
        begun = seen and (there >= wanted or conditions.get("ReplicaFailure") == "True")
        return None if begun else f"{what} is still starting"
    return None if seen and there == ready == wanted else f"{what} is not ready"


def holds_up(state: dict) -> bool:
    """An init container that fails or never ends. As long as it does, the others only say PodInitializing."""
    if "running" in state:
        return age(state["running"].get("startedAt")) >= 3
    reason = state.get("waiting", {}).get("reason", "PodInitializing")
    return state.get("terminated", {}).get("exitCode", 0) != 0 or reason not in ("ContainerCreating", "PodInitializing")


def age(moment: str | None) -> float:
    return (datetime.now(UTC) - datetime.fromisoformat(moment)).total_seconds() if moment else float("inf")
