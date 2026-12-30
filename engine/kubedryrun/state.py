"""Puts a cluster back as it was when it was new, whatever somebody has broken on it.

That is several times faster than a new cluster, and it needs nothing from the broken one, only its nodes.
"""

import hashlib
import time
from concurrent.futures import ThreadPoolExecutor
from typing import TYPE_CHECKING

from . import Problem, snapshot

if TYPE_CHECKING:
    from .hosts import Host

SAVED = "/var/lib/kubedryrun"
PATIENCE = 120  # seconds until everything must run again

# Docker mounts these three itself. The Pods of the kubelet have mounts too, and it makes them again.
FILES = "etc var/lib/kubelet $([ ! -d var/lib/etcd ] || echo var/lib/etcd)"
WITHOUT = "--exclude=etc/hosts --exclude=etc/hostname --exclude=etc/resolv.conf --exclude=var/lib/kubelet/pods"

STOP = """
systemctl stop kubelet
systemctl restart containerd
until crictl info >/dev/null 2>&1; do sleep 0.2; done
crictl ps -q | xargs -r crictl stop --timeout 0 >/dev/null
crictl pods -q | xargs -r crictl rmp -f >/dev/null
"""

SAVE = f"""
set -eo pipefail
{STOP}
mkdir -p {SAVED}
cd /
tar -cSf {SAVED}/files.tar {WITHOUT} {FILES}
find etc | sort > {SAVED}/etc
ls var/lib | sort > {SAVED}/lib
"""

# What is new has to go too, for example another manifest for the kubelet, or another folder with data of etcd
UNPACK = f"""
systemctl stop kubelet
cd /
find etc | sort | comm -23 - {SAVED}/etc | tac | xargs -r -d '\\n' rm -df
tar -xf {SAVED}/files.tar etc
systemctl daemon-reload
{STOP}
grep -o ' /var/lib/kubelet/pods/[^ ]*' /proc/mounts | xargs -r umount
rm -rf /var/lib/kubelet /var/lib/etcd/*
ls var/lib | sort | comm -23 - {SAVED}/lib | sed 's|^|/var/lib/|' | xargs -r -d '\\n' rm -rf
tar -xf {SAVED}/files.tar var
sysctl -qw net.ipv4.ip_forward=1
"""

# The saved cluster believes that all its Pods are ready and all its nodes are there. So it only counts what
# is newer: a sign of life from every node, and new Pods that somebody has planned, made and started.
WAIT = """
begin=$(date -u +%FT%TZ)
until kubectl get --raw=/readyz >/dev/null 2>&1; do sleep 0.3; done
made='.items | map(select(.metadata.ownerReferences[0].kind == "ReplicaSet"))'
kubectl get pod -A -o json | jq -r "$made[].metadata | .namespace + \\" \\" + .name" | while read -r space name; do
  kubectl -n "$space" delete pod "$name" --grace-period=0 --force
done >/dev/null 2>&1
until kubectl get lease -n kube-node-lease -o json | jq -e --arg begin "$begin" '.items | all(.spec.renewTime > $begin)' &&
  kubectl get pod -A -o json | jq -e --arg begin "$begin" "$made"' | length > 0 and all(
    .metadata.creationTimestamp >= $begin and any(.status.conditions[]?; .type == "Ready" and .status == "True"))'
do sleep 0.5; done >/dev/null 2>&1
"""


def on_every_node(host: "Host", script: str) -> None:
    with ThreadPoolExecutor() as pool:
        list(pool.map(lambda node: host.do(script, node=node, timeout=PATIENCE), host.nodes))


def save(host: "Host") -> None:
    """Remembers a new cluster, on its own nodes. It stops for that, because etcd must not write in the meantime."""
    on_every_node(host, SAVE)
    on_every_node(host, "systemctl start kubelet")
    host.do(WAIT, timeout=PATIENCE)


def restore(host: "Host") -> bool:
    """Returns whether the cluster runs again. If not, only a new one helps."""
    begin = time.monotonic()
    on_every_node(host, UNPACK)
    on_every_node(host, "systemctl start kubelet")
    return host.run(WAIT, timeout=PATIENCE - int(time.monotonic() - begin)).code == 0


# base writes its key into /etc/ssh when an exam starts
TRACES = f"""
cd /
find etc var/lib/kubelet opt/course -name ssh -prune -o -name pods -prune -o -name pki -prune -o \\
  -type f -newer {SAVED}/files.tar -exec sha256sum {{}} + 2>/dev/null
systemctl is-active kubelet containerd
"""


def footprint(host: "Host") -> str:
    """A checksum of what a learner can change. What a broken cluster does to its nodes and Pods does not count."""
    parts = [host.run(TRACES, node=node).out for node in host.nodes]
    try:
        found = snapshot.checksums(snapshot.objects(host))
        parts += sorted(f"{name} {sum}" for name, sum in found.items() if name.kind not in ("Node", "Pod"))
    except Problem:
        parts.append("no answer")
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()
