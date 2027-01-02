"""Puts a cluster back as it was when it was new, whatever somebody has broken on it.

That is several times faster than a new cluster, and it needs nothing from the broken one, only its nodes.
"""

import hashlib
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from . import Problem, snapshot

if TYPE_CHECKING:
    from .hosts import Host

SAVED = "/var/lib/kubedryrun"
PATIENCE = 120  # seconds until everything must run again

# Docker mounts the first three itself. Without etc/ssh, those who are logged in stay logged in, and in
# etc/kubedryrun the engine keeps its own notes. The Pods of the kubelet have mounts too, and it makes them again.
FILES = "etc var/lib/kubelet $([ ! -d var/lib/etcd ] || echo var/lib/etcd)"
KEEP = "etc/hosts", "etc/hostname", "etc/resolv.conf", "etc/ssh", "etc/kubedryrun"
WITHOUT = " ".join(f"--exclude={path}" for path in (*KEEP, "var/lib/kubelet/pods"))
UNITS = "systemctl list-units --type=service,socket,timer,path --state=active,activating --plain --no-legend | cut -d' ' -f1 | sort"
LIST = f"find etc {' '.join(f'-path {path} -prune -o' for path in KEEP)} -print | sort"

STOP = """
systemctl stop kubelet
systemctl restart containerd
until crictl info >/dev/null 2>&1; do sleep 0.2; done
# Both crictl and containerd give up after two seconds, which is too short while several clusters start
patiently() { for _ in 1 2 3 4 5; do "$@" && return; sleep 1; done; return 1; }
patiently sh -c 'crictl ps -q | xargs -r crictl --timeout 30s stop --timeout 0 >/dev/null'
patiently sh -c 'crictl pods -q | xargs -r crictl --timeout 30s rmp -f >/dev/null'
"""

SAVE = f"""
set -eo pipefail
{STOP}
mkdir -p {SAVED}
cd /
tar -cSf {SAVED}/files.tar {WITHOUT} {FILES}
{LIST} > {SAVED}/etc
ls var/lib | sort > {SAVED}/lib
{UNITS} > {SAVED}/units
cp /kind/old-ipv4 {SAVED}/address
"""

# A service goes on when its files are gone, so one that is new has to be stopped. Those of the system may come and go
END_SERVICES = f"""
{UNITS} | comm -23 - {SAVED}/units | while read -r unit; do
  case $(systemctl show --property FragmentPath --value "$unit") in
    /etc/* | "") systemctl stop "$unit" ;;
  esac
done
"""

# Docker may give a machine another address when it starts again. Then kind repairs these files and the certificate
# of the API server, but those in the archive still have the old address
NEW_ADDRESS = f"""
old=$(cat {SAVED}/address) new=$(cat /kind/old-ipv4)
if [ "$old" != "$new" ]; then
  grep -rlwF "$old" etc/kubernetes var/lib/kubelet/kubeadm-flags.env | xargs -r sed -i "s/\\b${{old//./\\\\.}}\\b/$new/g"
  [ ! -f etc/kubernetes/pki/apiserver.key ] || {{
    rm etc/kubernetes/pki/apiserver.crt etc/kubernetes/pki/apiserver.key
    kubeadm init phase certs apiserver --config /kind/kubeadm.conf
  }}
fi
"""

# Programs are big and hardly ever change. A scenario that replaces some keeps the old ones in {SAVED}/bin.
# What is new has to go too, for example another manifest for the kubelet, or another folder with data of etcd
UNPACK = f"""
systemctl stop kubelet
cd /
{END_SERVICES}
{LIST} | comm -23 - {SAVED}/etc | tac | xargs -r -d '\\n' rm -df
tar -xf {SAVED}/files.tar etc
systemctl daemon-reload
{STOP}
grep -o ' /var/lib/kubelet/pods/[^ ]*' /proc/mounts | xargs -r umount
rm -rf /var/lib/kubelet /var/lib/etcd/* /var/log/pods/* /var/log/containers/*
ls var/lib | sort | comm -23 - {SAVED}/lib | sed 's|^|/var/lib/|' | xargs -r -d '\\n' rm -rf
tar -xf {SAVED}/files.tar var
[ ! -d {SAVED}/bin ] || cp -a --remove-destination {SAVED}/bin/. usr/bin/
{NEW_ADDRESS}
sysctl -qw net.ipv4.ip_forward=1
"""

# The saved cluster believes that all its nodes are there and all its Pods are ready. So only what is newer than
# $BEGIN counts: a sign of life from every node, and a new start of every container.
WAIT = """
until kubectl get --raw=/readyz >/dev/null 2>&1; do sleep 0.3; done
until kubectl get lease -n kube-node-lease -o json | jq -e --arg begin "$BEGIN" '.items | all(.spec.renewTime > $begin)' &&
  kubectl get pod -A -o json | jq -e --arg begin "$BEGIN" '.items | length > 0 and all(
    .status.containerStatuses | length > 0 and all(.ready and .state.running.startedAt >= $begin))'
do sleep 0.5; done >/dev/null 2>&1
"""


def on_every_node(host: "Host", script: str) -> None:
    with ThreadPoolExecutor() as pool:
        list(pool.map(lambda node: host.do(script, node=node, timeout=PATIENCE), host.nodes))


def save(host: "Host") -> None:
    """Remembers a new cluster, on its own nodes. It stops for that, because etcd must not write in the meantime."""
    on_every_node(host, SAVE)
    if not go_on(host):
        raise Problem(f"The cluster {host.name} was stopped to save its state, and did not start again.")


def restore(host: "Host") -> bool:
    """Returns whether the cluster runs again. If not, only a new one helps."""
    on_every_node(host, UNPACK)
    return go_on(host)


def go_on(host: "Host") -> bool:
    begin = f"{datetime.now(UTC):%FT%TZ}"
    on_every_node(host, "systemctl start kubelet")
    return host.run(WAIT, timeout=PATIENCE, env={"BEGIN": begin}).code == 0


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
        # A broken API server may accept a connection and then say nothing. objects() would wait for that many times
        if host.run("kubectl get --raw=/readyz", timeout=5).code:
            raise Problem(f"{host.name} does not answer")
        found = snapshot.checksums(snapshot.objects(host))
        parts += sorted(f"{name} {sum}" for name, sum in found.items() if name.kind not in ("Node", "Pod"))
    except Problem:
        parts.append("no answer")
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()
