"""What is on a cluster, to see later what is new, missing or changed."""

import hashlib
import json
import time
from collections.abc import Iterable
from typing import TYPE_CHECKING, NamedTuple

from . import Problem

if TYPE_CHECKING:
    from .hosts import Host

# The cluster changes these all the time
IGNORED = (
    "events events.events.k8s.io leases.coordination.k8s.io endpoints endpointslices.discovery.k8s.io "
    "ipaddresses.networking.k8s.io nodes.metrics.k8s.io pods.metrics.k8s.io"
)


class Name(NamedTuple):
    group: str
    kind: str
    namespace: str
    name: str

    @property
    def type(self) -> str:
        """The type as kubectl understands it, also when two groups have the same kind."""
        return f"{self.kind}.{self.group}" if self.group else self.kind

    def __str__(self):
        return f"{self.kind} {self.name}" + (f" in {self.namespace}" if self.namespace else "")


def objects(host: "Host") -> dict[Name, dict]:
    """Every object that somebody made on purpose, without what the cluster itself keeps changing."""
    script = f"""
        types=$(kubectl api-resources --verbs=list -o name 2>/dev/null | grep -vxF "$(printf '%s\\n' {IGNORED})" | paste -sd,)
        kubectl get "$types" -A -o json --ignore-not-found"""
    for _ in range(3):
        done = host.run(script)
        if done.code == 0:
            return read(json.loads(done.out)["items"])
        time.sleep(1)  # a type can disappear between the two calls
    raise Problem(f"{host.name}: {done.reason}")


def read(items: Iterable[dict]) -> dict[Name, dict]:
    found = {}
    for item in items:
        meta = item["metadata"]
        if meta.get("ownerReferences") or "kube-aggregator.kubernetes.io/automanaged" in meta.get("labels", {}):
            continue  # comes and goes with the object it follows
        if meta["name"].startswith("bootstrap-token-") or meta["name"] == "cluster-info":
            continue  # part of creating the cluster, and changed by it a day later
        if item.get("spec", {}).get("signerName") == "kubernetes.io/kube-apiserver-client-kubelet":
            continue  # the request with which a node joined, deleted an hour later
        item.pop("status", None)
        for key in ("managedFields", "resourceVersion", "uid", "creationTimestamp", "generation"):
            meta.pop(key, None)
        group, _, _ = item["apiVersion"].rpartition("/")
        found[Name(group, item["kind"], meta.get("namespace", ""), meta["name"])] = item
    return found


def checksums(found: dict[Name, dict]) -> dict[Name, str]:
    return {
        name: hashlib.sha256(json.dumps(item, sort_keys=True).encode()).hexdigest()[:12] for name, item in found.items()
    }


def differences(before: dict[Name, str], after: dict[Name, str]) -> list[str]:
    return (
        [f"new: {name}" for name in after if name not in before]
        + [f"missing: {name}" for name in before if name not in after]
        + [f"changed: {name}" for name in before if name in after and before[name] != after[name]]
    )


def save_baseline(host: "Host") -> None:
    """Remembers the original state of a new cluster, on the cluster's own node."""
    rows = [[*name, checksum] for name, checksum in checksums(objects(host)).items()]
    host.do("cat > /etc/kubedryrun/baseline", stdin=json.dumps(rows))


def baseline(host: "Host") -> dict[Name, str]:
    return {Name(*row[:4]): row[4] for row in json.loads(host.do("cat /etc/kubedryrun/baseline"))}
