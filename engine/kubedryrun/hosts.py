"""Clusters, and running scripts on them. This is the only file that knows kind and Docker."""

import ctypes
import hashlib
import inspect
import io
import os
import re
import subprocess
import tarfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NamedTuple

from . import ROOT, Problem, proxy, say, snapshot, state
from .data import read_lines
from .exams import Exam
from .steps import WHERE, follow, log, step

PREFIX = "kubedryrun-"
ENGINE = "kubedryrun-engine"
NETWORK = "kubedryrun"
LOCK = ROOT / "images.lock"  # the digests of the ready-made images
NOTES = "/etc/kubedryrun"  # what the engine remembers about a host is kept on the host
ADMIN = "/etc/kubernetes/admin.conf"
ROOM = 64  # inotify instances for one cluster with a few Pods
ROOM_WITH_WORKER = 96
SHARED, OWN = 1300, 900  # MB of memory for a cluster with many tasks, and for one with a single task

MORE_INOTIFY = (
    "Raise the limit until the next restart of this machine with:\n"
    "  docker run --rm --privileged busybox:1.37 sysctl -w fs.inotify.max_user_instances=512"
)

# What a failed download of an image usually means. Docker and containerd word these errors, not we.
# Nothing here is about "docker login", because no download in this file uses the login of the learner.
DOWNLOADS = [
    (
        r"toomanyrequests|429 too many requests|pull rate limit",
        "The registry allows no more downloads from your address for now. Wait a few hours and try again.",
    ),
    (
        r"x509:|certificate problem|certificate_verify_failed|certificate signed by unknown authority",
        "The certificate of the server is not trusted. A company proxy or traffic inspection is the likely reason.",
    ),
    (
        r"no such host|could not resolve|temporary failure (in name resolution|resolving)|bad address|i/o timeout"
        r"|deadline ?exceeded|tls handshake timeout|network is unreachable|connection (refused|reset by peer)",
        "The server could not be reached. Check your internet connection and try again.",
    ),
]

# Gives the candidate a fresh home folder. The folder itself stays, because a shell may be in it.
NEW_HOME = """
find /home/candidate -mindepth 1 -delete
cp -rT /etc/skel /home/candidate
chown -R candidate: /home/candidate
"""

PREPARE = f"""
set -eu
mkdir -p {NOTES} /opt/course
echo "$HOST" > {NOTES}/name
for home in /root /etc/skel; do install -D -m 600 {ADMIN} $home/.kube/config; done
rm -f /etc/skel/.bash_logout # it clears the screen, also the one of the learner's own terminal
{NEW_HOME}
# The cluster deletes this token by itself after a day, which would look like somebody's change.
kubectl -n kube-system delete secret bootstrap-token-abcdef --ignore-not-found
# The real hosts have these two, and only this place has the version that fits
etcd=/run/containerd/io.containerd.runtime.v2.task/k8s.io/$(crictl ps -q --name etcd)/rootfs/usr/local/bin
cp "$etcd/etcdctl" "$etcd/etcdutl" /usr/local/bin/
kubectl get namespace kube-system -o jsonpath='{{.metadata.uid}}' > {NOTES}/identity
"""

# From the first node, "ssh worker" leads to the other one. Prints the key that must be let in there.
WAY_TO_WORKER = f"""
set -eu
ssh-keygen -q -t ed25519 -N '' -C worker -f /root/.ssh/id_ed25519
install -D -m 600 /root/.ssh/id_ed25519 /etc/skel/.ssh/id_ed25519
printf '%s\\n' 'Host worker' "  HostName $WORKER" '  User candidate' '  StrictHostKeyChecking no' \\
  '  UserKnownHostsFile /dev/null' '  LogLevel ERROR' > /etc/ssh/ssh_config.d/worker.conf
{NEW_HOME}
cat /root/.ssh/id_ed25519.pub
"""

PREPARE_WORKER = f"""
set -eu
mkdir -p {NOTES}
echo worker > {NOTES}/name
rm -f /home/candidate/.bash_logout
cat > /etc/ssh/candidate_keys
"""

# Before that, a command ends up in the top control group of the node, and that must be empty for the kubelet
BOOTED = """
cd /sys/fs/cgroup
{ [ ! -f cgroup.controllers ] || [ -n "$(cat cgroup.subtree_control)" ]; } && systemctl show --property Version >/dev/null
"""

# On the server's side, because a large type does not fit into the note that kubectl leaves on an object otherwise.
ADD = """
set -eo pipefail
kubectl apply --server-side -f -
kubectl get crd -o name | xargs -r kubectl wait --for=condition=Established --timeout=30s
"""

# Prints "yes" if a NetworkPolicy really blocks. On some kernels it silently does nothing.
PROBE = """
set -e
kubectl create namespace kubedryrun-probe
trap 'kubectl delete pod --all --grace-period=1 --wait=false; kubectl delete namespace kubedryrun-probe' EXIT
kubectl run server --image=busybox:1.37 -- httpd -f -p 80 -h /etc
kubectl run client --image=busybox:1.37 -- sleep 3600
kubectl wait pod --all --for=condition=Ready --timeout=120s
ip=$(kubectl get pod server -o jsonpath='{.status.podIP}')
reaches() { kubectl exec client -- wget -qO- -T1 "http://$ip/passwd"; }
until reaches; do sleep 0.3; done
kubectl apply -f - <<'END'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: deny}
spec: {podSelector: {}, policyTypes: [Ingress]}
END
for i in $(seq 10); do reaches || { echo POLICIES=yes; exit; }; sleep 0.5; done
echo POLICIES=no
"""


# The steps of kind, and what they mean for somebody who waits. Whatever else it says is only in the log
KIND = {
    "Preparing nodes": "Starting the machines",
    "Starting control-plane": "Starting Kubernetes",
    "Installing CNI": "Installing the network",
    "Installing StorageClass": "Installing the storage",
    "Joining worker nodes": "Adding the second machine",
    "Waiting": "Waiting until all machines are ready",
}


class Done(NamedTuple):
    code: int
    out: str
    err: str

    @property
    def reason(self) -> str:
        """The last things it said, to explain a failure. curl and wget may show the address of a proxy."""
        said = proxy.hide_login(self.err.strip() or self.out.strip())
        return "\n".join(said.splitlines()[-5:]) or f"exit code {self.code}"


class Host:
    """A cluster. Its node is also the machine that learners log in to."""

    def __init__(self, name: str):
        self.name = name
        self.cluster = PREFIX + name
        self.container = f"{self.cluster}-control-plane"

    @property
    def nodes(self) -> list[str]:
        """The containers of all its nodes. The first one is the machine that learners log in to."""
        label = f"label=io.x-k8s.kind.cluster={self.cluster}"
        return sorted(docker("ps", "-a", "--filter", label, "--format", "{{.Names}}").split())

    def __repr__(self):
        return f"Host({self.name!r})"

    def run(self, script: str, user="root", namespace: str | None = None, timeout=60, stdin="", env=None, node=None) -> Done:
        """Runs a Bash script on the host or another node, as root or in a login shell of the candidate."""
        env = dict(env or {})
        if user == "root":
            where, shell = "/", ["bash", "-c"]
        else:
            env |= {"HOME": f"/home/{user}", "USER": user, "LOGNAME": user}
            # kind sets KUBECONFIG for the whole container, but someone who logs in does not have it
            where, shell = f"/home/{user}", ["env", "-u", "KUBECONFIG", "bash", "-lc"]
        if namespace:
            # kubectl merges both files, so the namespace is preset and nothing else changes
            script = (
                f"printf 'apiVersion: v1\\nkind: Config\\ncurrent-context: task\\ncontexts:\\n- name: task\\n"
                f"  context: {{cluster: {self.cluster}, user: kubernetes-admin, namespace: {namespace}}}\\n'"
                f" > /run/{namespace}.conf\nexport KUBECONFIG=/run/{namespace}.conf:{ADMIN}\n{script}"
            )
        settings = [part for key, value in env.items() for part in ("-e", f"{key}={value}")]
        command = ["docker", "exec", "-i", "-u", user, "-w", where, *settings, node or self.container]
        command += ["timeout", "-k", "5", str(timeout), *shell, script]
        try:
            done = subprocess.run(command, input=stdin.encode(), capture_output=True, timeout=timeout + 30)
        except subprocess.TimeoutExpired:
            return Done(124, "", f"{self.name} does not answer")
        return Done(done.returncode, done.stdout.decode(errors="replace"), done.stderr.decode(errors="replace"))

    def shell(self) -> None:
        """A shell for the learner, in the terminal in which the engine runs."""
        env = {"HOME": "/home/candidate", "USER": "candidate", "TERM": os.environ.get("TERM", "xterm")}
        settings = [part for key, value in env.items() for part in ("-e", f"{key}={value}")]
        command = ["docker", "exec", "-it", "-u", "candidate", "-w", "/home/candidate", *settings, self.container]
        subprocess.run([*command, "env", "-u", "KUBECONFIG", "bash", "-l"])

    def do(self, script: str, **options) -> str:
        """Like run, but a failure is a problem."""
        done = self.run(script, **options)
        if done.code:
            raise Problem(f"{self.name}: {done.reason}")
        return done.out

    def send(self, folder: Path, to: str) -> None:
        """Copies a folder. "docker cp" cannot reach all places on a kind node, a tar stream can."""
        buffer = io.BytesIO()
        with tarfile.open(fileobj=buffer, mode="w") as tar:
            for path in [folder, *sorted(folder.rglob("*"))]:
                info = tar.gettarinfo(path, path.relative_to(folder).as_posix())
                info.uname = info.gname = "candidate"
                info.mode = 0o755 if info.mode & 0o100 else 0o644
                if info.isreg():
                    with path.open("rb") as file:
                        tar.addfile(info, file)
                else:
                    tar.addfile(info)
        command = ["docker", "exec", "-i", self.container, "sh", "-c", 'mkdir -p "$1" && tar -x -C "$1"', "sh", to]
        done = subprocess.run(command, input=buffer.getvalue(), capture_output=True)
        if done.returncode:
            raise Problem(f"{self.name}: {done.stderr.decode().strip()}")

    def note(self, name: str) -> str | None:
        done = self.run(f"cat {NOTES}/{name}")
        return None if done.code else done.out.strip()

    def state(self) -> str | None:
        return docker("inspect", "-f", "{{.State.Status}}", self.container, check=False) or None

    def identity(self) -> str | None:
        """Which cluster this is, also while it is broken. A new one with the same name is another one."""
        return self.note("identity")

    def wake(self) -> bool:
        """Starts the machines again if they were stopped. Returns whether they were."""
        if self.state() in (None, "running"):
            return False
        say(f"Starting the cluster {self.name} again.")
        step(self.name, "Starting it again")
        docker("start", *self.nodes)
        self.boot()
        return True

    def restart(self) -> None:
        """What happens to a cluster when the computer starts again."""
        docker("stop", "-t", "30", *self.nodes)
        self.wake()
        self.answers()

    def boot(self) -> None:
        """Waits until systemd runs on all nodes. kind does not start the kubelet while a command that came earlier runs."""
        for node in self.nodes:
            for _ in range(100):
                if self.run(BOOTED, node=node, timeout=5).code == 0:
                    break
                time.sleep(0.2)

    def answers(self, within=120) -> bool:
        """Waits until the cluster and everything that belongs to it is ready. What learners made does not count."""
        script = f"""
            try() {{ until "$@" >/dev/null 2>&1; do revive; sleep 0.5; done; }}
            # After a start the add-ons run before the network does, and crash. Kubernetes waits longer before
            # each new try, but a new Pod starts at once.
            revive() {{
              kubectl get pod -A -o json 2>/dev/null | jq -r '.items[]
                | select(any(.status.containerStatuses[]?.state; .terminated or .waiting.reason == "CrashLoopBackOff"))
                | .metadata | .namespace + " " + .name' | while read -r space name; do
                ! grep -q "^$space " {NOTES}/deployments || kubectl -n "$space" delete pod "$name" --wait=false
              done
            }}
            try kubectl get --raw=/readyz
            # Right after a start the cluster still reports its old state, so ask metrics-server itself.
            # Without it Kubernetes cannot even delete a namespace.
            for api in $(kubectl get apiservice -o json |
                jq -r '.items[].spec | select(.service) | "/apis/\\(.group)/\\(.version)"'); do
              try kubectl get --raw="$api"
            done
            kubectl wait node --all --for=condition=Ready --timeout={within}s &&
            while read -r space name; do
              try kubectl -n "$space" wait deployment "$name" --for=condition=Available --timeout=1s
            done < {NOTES}/deployments"""
        return self.run(script, timeout=within).code == 0


def docker(*arguments: str, check=True, timeout=None, stdin: str | None = None) -> str:
    try:
        done = subprocess.run(["docker", *arguments], input=stdin, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise Problem(f"docker {arguments[0]} does not answer") from None
    if done.returncode and check:
        raise Problem(f"docker {arguments[0]} failed: {proxy.hide_login(done.stderr.strip())}")
    return "" if done.returncode else done.stdout.strip()


# --- what a cluster is made of ----------------------------------------------


def versions() -> dict[str, str]:
    return dict(line.split("=", 1) for line in read_lines(ROOT / "versions.env"))


def tools(*names: str) -> dict[str, str]:
    """The versions and checksums of these tools."""
    return {key: value for key, value in versions().items() if key.startswith(names)}


def checksum(*parts: object) -> str:
    """Of texts, and of folders with all their files."""
    total = hashlib.sha256()
    for part in parts:
        if isinstance(part, Path):
            files = sorted(p for p in part.rglob("*") if p.is_file())
            part = [(p.relative_to(part).as_posix(), p.read_bytes()) for p in files]
        total.update(repr(part).encode())
    return total.hexdigest()[:12]


def node_image(exam: Exam) -> str:
    image = build("node", {"NODE_IMAGE": exam.node_image, **tools("HELM", "YQ")}, "the cluster")
    if not behind_proxy():
        return image
    certificates = proxy.certificates()
    return build("behind-proxy", {"NODE_IMAGE": image, "CERTIFICATES": certificates and checksum(certificates)}, "your network")


def behind_proxy() -> tuple:
    """What else goes into a cluster behind a proxy. Nothing for everybody else, so their clusters stay as they are."""
    needed = proxy.settings(), proxy.certificates()
    return (*needed, ROOT / "images/behind-proxy") if any(needed) else ()


def build(name: str, settings: dict[str, str], use: str) -> str:
    """The image from images/<name>/. Its name changes with everything in it.

    Only an image with a digest in images.lock is downloaded, so nobody can put another one in its place."""
    folder = ROOT / "images" / name
    image = f"{PREFIX}{name}:{checksum(folder, settings)}"
    if not docker("image", "inspect", "-f", "{{.Id}}", image, check=False):
        say(f"Preparing the image for {use}. This is only needed once per version.")
        step("images", f"Preparing the one for {use}")
        recorded = dict(line.split() for line in read_lines(LOCK))
        ready = f"{versions()['REGISTRY']}/{PREFIX}{name}@{recorded.get(image)}"
        if image in recorded and download(ready):
            docker("tag", ready, image)
        else:
            options = [f"--build-arg={key}={value}" for key, value in settings.items()]
            if name != "behind-proxy":  # it needs no network, and Docker keeps these in the history of its builds
                options += [f"--build-arg={key}" for key in proxy.settings()]  # a value may have a password in it
            recipe = (folder / "Dockerfile").read_text()
            if proxy.certificates():
                options += ["--secret", f"id=certificates,src={proxy.CERTIFICATES}"]
                recipe = proxy.trusting(recipe)
            try:
                # Not "-q", because that hides what a failing step said
                docker("build", "--progress=plain", "-t", image, *options, "-f", "-", str(folder), stdin=recipe)
            except Problem as problem:
                end = "\n".join(problem.text.splitlines()[-25:])
                raise Problem(f"The image for {use} could not be built.\n{explain_download(end)}") from None
        step("images", "Ready", ready=True)
    return image


def download(image: str) -> bool:
    """A failure is not a problem, because the image can be built instead."""
    try:
        docker("pull", "-q", image)
    except Problem as problem:
        say(f"The ready-made image could not be downloaded, so it is built here instead.\n{explain_download(problem.text)}")
        return False
    return True


def stamp(exam: Exam, layout: str) -> str:
    """Changes with everything that goes into a cluster, so an old one is noticed."""
    folders = ROOT / "images/node", ROOT / "clusters" / layout
    code = PREPARE, WAY_TO_WORKER, PREPARE_WORKER, ADD, PROBE
    code += tuple(inspect.getsource(part) for part in (rebuild, snapshot, state))
    return checksum(*folders, exam.node_image, tools("HELM", "YQ"), *code, *behind_proxy())


# --- creating and removing clusters -----------------------------------------


@follow()
def ensure(exam: Exam, name: str) -> Host:
    """The cluster with this name. It is reused if it still fits, otherwise a new one is made."""
    host = Host(name)
    host.wake()
    if not fits(exam, host):
        rebuild(exam, host)
    step(name, "Ready", ready=True)
    return host


def fits(exam: Exam, host: Host) -> bool:
    if host.note("stamp") != stamp(exam, exam.layout(host.name)):
        return False
    step(host.name, "Waiting until it is ready")
    # Somebody may have broken an own cluster on purpose. It is put back before each use, and that shows if it works
    return host.name in exam.own_hosts or host.answers()


@follow()
def ensure_all(exam: Exam, names: list[str]) -> dict[str, Host]:
    """Several clusters, made at the same time."""
    node_image(exam)
    if new := [name for name in names if not Host(name).state()]:
        check_room(sum(room(exam, name) for name in new))
    with ThreadPoolExecutor() as pool:
        return dict(zip(names, pool.map(lambda name: ensure(exam, name), names)))


def wake(name: str, broken: bool = False) -> Host | None:
    """A cluster that is already there, with everything on it. It is never built again. A broken one never gets ready."""
    host = Host(name)
    if not host.state():
        return None
    host.wake()
    if not broken:
        step(name, "Waiting until it is ready")
        host.answers()
    step(name, "Ready", ready=True)
    return host


@follow()
def rebuild(exam: Exam, host: Host) -> Host:
    layout = ROOT / "clusters" / exam.layout(host.name)
    if not (layout / "kind.yaml").is_file():
        raise Problem(f"There is no cluster layout '{layout.name}' in clusters/", exam.path / "exam.yaml")
    image = node_image(exam)
    remove(*host.nodes)
    check_room(room(exam, host.name))
    say(f"Creating the cluster {host.name}. This takes about two minutes.")
    step(host.name, "Creating the cluster")
    command = ["kind", "create", "cluster", "--name", host.cluster, "--image", image, "--config", "-"]
    # A file per cluster: kind locks it, and two clusters may start at the same time
    command += ["--kubeconfig", f"/tmp/{host.name}.kubeconfig", "--wait", "180s"]
    create(host, command, (layout / "kind.yaml").read_text())

    step(host.name, "Setting up the machines")
    host.do(PREPARE, env={"HOST": host.name})
    for worker in host.nodes[1:]:
        key = host.do(WAY_TO_WORKER, env={"WORKER": worker})
        host.do(PREPARE_WORKER, stdin=key, node=worker)
    for addon in sorted(layout.glob("*.yaml")):  # one after the other, as traefik.yaml needs the types of the Gateway API
        if addon.name != "kind.yaml":
            step(host.name, f"Installing {addon.stem}")
            host.do(ADD, stdin=addon.read_text())
    columns = "custom-columns=:.metadata.namespace,:.metadata.name"
    host.do(f"kubectl get deployment -A --no-headers -o {columns} > {NOTES}/deployments")
    step(host.name, "Waiting for the add-ons")
    with ThreadPoolExecutor() as pool:
        probe = pool.submit(host.do, PROBE, namespace="kubedryrun-probe", timeout=180)
        if not host.answers(within=180):
            raise Problem(f"The cluster {host.name} started, but its add-ons did not get ready.")
        policies = "yes" if "POLICIES=yes" in probe.result() else "no"
    host.do(f"echo {policies} > {NOTES}/policies")
    snapshot.save_baseline(host)
    if host.name in exam.own_hosts:
        step(host.name, "Saving its state")
        state.save(host)
    host.do(f"echo {stamp(exam, layout.name)} > {NOTES}/stamp")  # last, so a cluster that is only half made is never used
    return host


def create(host: Host, command: list[str], config: str) -> None:
    """Runs kind. What it says is in the log at once, so nobody has to wait for the end to see what it does."""
    env, said = {**os.environ, "KIND_EXPERIMENTAL_DOCKER_NETWORK": NETWORK}, []
    pipes = {"stdin": subprocess.PIPE, "stdout": subprocess.PIPE, "stderr": subprocess.STDOUT}
    with subprocess.Popen(command, text=True, env=env, **pipes) as kind:
        kind.stdin.write(config)
        kind.stdin.close()
        for line in map(proxy.hide_login, kind.stdout):  # it shows the whole command that failed
            said.append(line)
            log(host.name, line.rstrip())
            for name, text in KIND.items():
                if line.startswith(f" • {name}"):
                    step(host.name, text)
    if kind.returncode:
        raise Problem(f"The cluster did not start. {explain(''.join(said))}\n{WHERE}")


def ours() -> list[str]:
    """All containers that belong to us, except the engine itself."""
    names = docker("ps", "-a", "--filter", f"name=^{PREFIX}", "--format", "{{.Names}}").split()
    return sorted(name for name in names if name != ENGINE)


def remove(*containers: str) -> None:
    if containers:
        docker("rm", "-f", "-v", *containers)


def remove_all() -> list[str]:
    containers = ours()
    remove(*containers)
    docker("network", "rm", NETWORK, check=False)
    return containers


# --- why a cluster may not start --------------------------------------------


def free_inotify(needed: int) -> int:
    """How many inotify instances root can still open, up to `needed`. Clusters count as the same user."""
    libc = ctypes.CDLL(None)
    opened = []
    while len(opened) < needed and (handle := libc.inotify_init1(0)) >= 0:
        opened.append(handle)
    for handle in opened:
        os.close(handle)
    return len(opened)


def room(exam: Exam, name: str) -> int:
    return ROOM_WITH_WORKER if name in exam.own_hosts else ROOM


def free_memory() -> int:
    """In MB. A container sees the memory of the whole machine, or of the virtual one in which Docker runs."""
    (available,) = (line.split()[1] for line in read_lines(Path("/proc/meminfo")) if line.startswith("MemAvailable"))
    return int(available) // 1024


def room_for_own(exam: Exam) -> int:
    """How many own clusters this machine has the memory for, next to the shared ones."""

    def new(names: list[str]) -> list[str]:
        return [name for name in names if Host(name).state() != "running"]

    more = max(0, free_memory() - SHARED * len(new(exam.hosts))) // OWN
    return min(len(exam.own_hosts), len(exam.own_hosts) - len(new(exam.own_hosts)) + more)


def check_room(needed: int) -> None:
    free = free_inotify(needed)
    if free < needed:
        raise Problem(f"This needs {needed} more inotify instances, but this machine only allows {free}. {MORE_INOTIFY}")


def explain_download(output: str) -> str:
    """The error of a download, with a plain sentence before it if the cause is a known one."""
    advice = next((text for pattern, text in DOWNLOADS if re.search(pattern, output, re.IGNORECASE)), None)
    return f"{advice}\n{output}" if advice else output


def explain(output: str) -> str:
    if "no space left on device" in output:
        return "The disk is full. See what Docker uses with: docker system df"
    if "too many open files" in output:
        return f"There are too few inotify instances. {MORE_INOTIFY}"
    reason = next((line for line in output.splitlines() if line.startswith("ERROR")), output.strip()[-500:])
    meminfo = dict(line.split(":", 1) for line in Path("/proc/meminfo").read_text().splitlines())
    free = int(meminfo["MemAvailable"].split()[0]) // 1024
    return f"Only {free} MB of memory are free, and a cluster needs about 1000. {reason}" if free < 1000 else reason
