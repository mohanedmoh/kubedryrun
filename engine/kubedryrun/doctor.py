"""Checks whether this machine can run kubedryrun. It only looks, and its report is made to be pasted into an issue.

So nothing in it may name a person, a machine or a folder, and it never shows an error message of another program.
"""

import json
import os
import re
import socket
import ssl
import threading
import time
from collections.abc import Callable
from http.client import HTTPException
from typing import NamedTuple
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

from . import hosts, say, session
from .exams import Exam, all_exams, load_exam

ONE = 1000  # MB of memory for the cluster on which one question is practised
IMAGE_DISK, SHARED_DISK, OWN_DISK = 1300, 1600, 2400  # MB: the node image once, then each cluster
MORE_MEMORY = "Stop other programs, or give Docker more memory."
MORE_DISK = "Free some disk space. docker system df shows what Docker uses."
NETWORK = "Check your internet connection. README.md says what to set if you are behind a proxy."
ARCHITECTURES = {"x86_64": "amd64", "amd64": "amd64", "aarch64": "arm64", "arm64": "arm64"}


class Check(NamedTuple):
    level: str  # ok, warn or FAIL
    name: str
    text: str
    advice: str = ""  # what to do, if it is not ok


class Machine(NamedTuple):
    states: dict[str, str]  # host: the state of its cluster
    memory_free: int  # all sizes in MB
    memory_total: int
    disk_free: int
    inotify_free: int
    image: bool  # whether the node image is there
    mac: bool

    @property
    def more_memory(self) -> str:
        return f"{MORE_MEMORY} In Docker Desktop: Settings, Resources." if self.mac else MORE_MEMORY


class Site(NamedTuple):
    name: str
    url: str
    use: str  # what it is needed for


def gb(megabytes: int) -> str:
    return f"{megabytes / 1024:.1f} GB"


# --- what the machine is big enough for --------------------------------------


def needs(exam: Exam, machine: Machine, own: int) -> tuple[int, int, int]:
    """The memory, disk space and inotify instances that an exam still needs, with this many own clusters."""
    names = [*exam.hosts, *exam.own_hosts[:own]]
    waiting = [name for name in names if machine.states.get(name) != "running"]
    missing = [name for name in names if name not in machine.states]
    memory = sum(hosts.OWN if name in exam.own_hosts else hosts.SHARED for name in waiting)
    disk = sum(OWN_DISK if name in exam.own_hosts else SHARED_DISK for name in missing)
    disk += IMAGE_DISK if missing and not machine.image else 0
    return memory, disk, sum(hosts.room(exam, name) for name in waiting)


def own_clusters(exam: Exam, machine: Machine) -> int:
    """As hosts.room_for_own counts them when an exam starts."""
    running = sum(machine.states.get(name) == "running" for name in exam.own_hosts)
    more = max(0, machine.memory_free - needs(exam, machine, 0)[0]) // hosts.OWN
    return min(len(exam.own_hosts), running + more)


def exam_room(exam: Exam, machine: Machine) -> Check:
    own, wanted = own_clusters(exam, machine), len(exam.own_hosts)
    memory, disk, inotify = needs(exam, machine, own)
    short = []
    if memory > machine.memory_total:
        short.append((f"needs {gb(memory)} of memory, and Docker has only {gb(machine.memory_total)}", machine.more_memory))
    elif memory > machine.memory_free:
        short.append((f"needs {gb(memory)} of free memory", machine.more_memory))
    elif own < wanted:
        short.append((f"gets {own} of {wanted} tasks about a broken cluster", machine.more_memory))
    if disk > machine.disk_free:
        short.append((f"needs {gb(disk)} of disk space", MORE_DISK))
    if inotify > machine.inotify_free:
        short.append((f"needs {inotify} inotify instances", "Raise the limit with the command at the line inotify."))
    name = f"{exam.key.upper()} exam"
    if not short:
        return Check("ok", name, "this machine is big enough")
    return Check("warn", name, ", ".join(text for text, _ in short), "\n".join(dict.fromkeys(a for _, a in short)))


def one_question(exams: list[Exam], machine: Machine) -> Check:
    name = "One question"
    if any(machine.states.get(exam.hosts[0]) == "running" for exam in exams):
        return Check("ok", name, "this machine is big enough, a cluster for it is running")
    disk = SHARED_DISK + (0 if machine.image else IMAGE_DISK)
    short = []
    if ONE > machine.memory_free:
        short.append((f"needs {gb(ONE)} of free memory", machine.more_memory))
    if disk > machine.disk_free:
        short.append((f"needs {gb(disk)} of disk space", MORE_DISK))
    if hosts.ROOM > machine.inotify_free:
        short.append((f"needs {hosts.ROOM} inotify instances", hosts.MORE_INOTIFY))
    if not short:
        return Check("ok", name, "this machine is big enough")
    return Check("FAIL", name, ", ".join(text for text, _ in short), "\n".join(dict.fromkeys(a for _, a in short)))


# --- Docker, clusters and the exam -------------------------------------------


def docker_checks(info: dict, client: str) -> list[Check]:
    system, architecture = info["OperatingSystem"], info["Architecture"]
    rootless = any("name=rootless" in option for option in info.get("SecurityOptions") or [])
    cpus, cgroup = info["NCPU"], info.get("CgroupVersion")
    found = [Check("ok", "Docker", f"client {client}, server {info['ServerVersion']}, {system}")]
    found.append(Check("ok", "Mode", "rootless" if rootless else "not rootless"))
    if architecture in ARCHITECTURES:
        found.append(Check("ok", "Architecture", ARCHITECTURES[architecture]))
    else:
        found.append(Check("FAIL", "Architecture", architecture, "Use a machine with an Intel or ARM processor of 64 bits."))
    advice = "" if cgroup == "2" else "Switch this machine to cgroup v2, because Kubernetes does not start without it."
    found.append(Check("ok" if cgroup == "2" else "FAIL", "Control groups", f"cgroup v{cgroup}", advice))
    advice = "" if cpus >= 2 else "Give Docker at least 2 CPUs."
    found.append(Check("ok" if cpus >= 2 else "warn", "CPUs", str(cpus), advice))
    return found


def host_states(containers: dict[str, str]) -> dict[str, str]:
    """The state of each of our clusters. It is only running if all its nodes are."""
    states: dict[str, str] = {}
    for name, state in containers.items():
        if node := re.fullmatch(r"kubedryrun-(.+?)-(control-plane|worker\d*)", name):
            if states.get(node[1], "running") == "running":
                states[node[1]] = state
    return states


def clusters(containers: dict[str, str], known: list[str]) -> list[Check]:
    """Only names that an exam gives are shown, as anybody can call a container kubedryrun-something."""
    found, shown = [], {hosts.ENGINE, "kubedryrun-base"}
    for host in sorted(set(known) & set(host_states(containers))):
        nodes = [name for name in containers if re.fullmatch(rf"kubedryrun-{host}-(control-plane|worker\d*)", name)]
        shown.update(nodes)
        states = sorted({containers[name] for name in nodes})
        if states == ["running"]:
            found.append(Check("ok", f"Cluster {host}", "running"))
        elif set(states) <= {"exited", "created"}:
            found.append(Check("ok", f"Cluster {host}", "stopped, it starts again when it is needed"))
        else:
            advice = "Use it again to start all of it, or remove all clusters with ./dryrun down."
            found.append(Check("warn", f"Cluster {host}", ", ".join(states), advice))
    found = found or [Check("ok", "Clusters", "none")]
    if containers.get(hosts.ENGINE) == "running":
        found.append(Check("ok", "kubedryrun", "a command is running at the moment"))
    if other := len(set(containers) - shown):
        plural = "container" if other == 1 else "containers"
        found.append(Check("ok", "Other", f"{other} more {plural} whose name starts with kubedryrun-"))
    return found


def unfinished() -> Check:
    name = "Unfinished exam"
    try:
        last = session.load()
    except Exception:  # the reason can contain paths
        return Check("warn", name, "cannot be read", "Give it up with ./dryrun exam --discard")
    if not last or last.state == "done":
        return Check("ok", name, "none")
    left = "the time is over" if last.state == "grading" else f"{last.seconds_left() // 60} minutes left"
    return Check("ok", name, f"{last.exam.key.upper()}, {len(last.tasks)} tasks, {left}, ./dryrun exam goes on with it")


# --- the network --------------------------------------------------------------


def sites(registry: str) -> list[Site]:
    """Where images and programs come from. Only the host of the registry is shown."""
    host = registry.split("/")[0]
    return [
        Site(host, f"https://{host}/v2/", "without it the images are built here, which is slower"),
        Site("registry-1.docker.io", "https://registry-1.docker.io/v2/", "for images"),
        Site("mirror.gcr.io", "https://mirror.gcr.io/v2/", "for images"),
        Site("registry.k8s.io", "https://registry.k8s.io/v2/", "for images"),
        Site("github.com", "https://github.com/", "for building images and for a few questions"),
        Site("get.helm.sh", "https://get.helm.sh/", "for building images"),
        Site("dl.k8s.io", "https://dl.k8s.io/", "for a few questions"),
        Site("download.falco.org", "https://download.falco.org/", "for a few questions"),
    ]


def reach(url: str) -> str | None:
    """Why a site cannot be reached. Any answer of it counts, also "not found"."""
    try:
        urlopen(url, timeout=5).close()
    except HTTPError as error:
        return "the proxy asks for a password" if error.code == 407 else None
    except URLError as error:
        if "failed: 407" in str(error.reason):  # all sites use https, so this is the usual way to hear of it
            return "the proxy asks for a password"
        reasons = {socket.gaierror: "the name cannot be resolved", TimeoutError: "no answer in time"}
        reasons[ssl.SSLCertVerificationError] = "its certificate is not trusted"
        return reasons.get(type(error.reason), "no connection")
    except (OSError, HTTPException, ValueError):
        return "no connection"
    return None


def network(wanted: list[Site], ask: Callable[[str], str | None], patience=8.0) -> list[Check]:
    """Asks all sites at the same time. One that hangs is left behind, also while its name is looked up."""
    answers: dict[str, str | None] = {}
    threads = [threading.Thread(target=lambda s=site: answers.update({s.name: ask(s.url)}), daemon=True) for site in wanted]
    for thread in threads:
        thread.start()
    end = time.monotonic() + patience
    for thread in threads:
        thread.join(max(0, end - time.monotonic()))
    found = []
    for site in wanted:
        why = answers.get(site.name, "no answer in time")
        found.append(Check("warn", site.name, f"{why}, {site.use}", NETWORK) if why else Check("ok", site.name, "answers"))
    if {check.name for check in found if check.level != "ok"} >= {"registry-1.docker.io", "mirror.gcr.io"}:
        text = "neither Docker Hub nor its mirror answers, so new clusters get no images"
        found.append(Check("FAIL", "Images", text, NETWORK))
    return found


# --- the report ---------------------------------------------------------------


def render(sections: list[tuple[str, list[Check]]]) -> str:
    lines = ["kubedryrun doctor"]
    for title, found in sections:
        lines += ["", title]
        for check, after in zip(found, [*found[1:], None]):
            lines.append(f"  {check.level:<4}  {check.name:<20}  {check.text}")
            if not after or after.advice != check.advice:  # the same advice is said once, below all that it is for
                lines += [f"        {line}" for line in check.advice.splitlines()]
    levels = [check.level for _, found in sections for check in found]
    words = ("FAIL", "failure"), ("warn", "warning")
    summary = [f"{levels.count(level)} {word}{'s' * (levels.count(level) > 1)}" for level, word in words if level in levels]
    return "\n".join([*lines, "", ", ".join(summary) or "Everything is fine."]) + "\n"


def attempt(name: str, check: Callable[[], list[Check]]) -> list[Check]:
    """A check that breaks must not stop the others. Its message may name folders, so only its kind is shown."""
    try:
        return check()
    except Exception as error:
        return [Check("warn", name, f"could not be checked ({type(error).__name__})", "Report this in an issue.")]


def free_disk() -> int:
    """In MB. The file system of a container is on the disk where Docker keeps its data."""
    found = os.statvfs("/")
    return found.f_bavail * found.f_frsize // 2**20


def containers() -> dict[str, str]:
    """Only ours, each with its state."""
    columns = "{{.Names}}\t{{.State}}"
    found = hosts.docker("ps", "-a", "--filter", f"name=^{hosts.PREFIX}", "--format", columns, timeout=20)
    return dict(line.split("\t") for line in found.splitlines())


def run() -> int:
    say("Checking this machine. This takes a few seconds.")
    system = os.environ.get("KUBEDRYRUN_HOST", "unknown")
    exams: list[Exam] = []
    info: dict = {}

    def about() -> list[Check]:
        exams.extend(load_exam(key) for key in all_exams())
        images = dict.fromkeys(exam.node_image.split("@")[0] for exam in exams)
        return [
            Check("ok", "kubedryrun", os.environ.get("KUBEDRYRUN_VERSION", "unknown")),
            Check("ok", "Node image", ", ".join(images)),
            Check("ok", "kind", hosts.versions()["KIND"]),
            Check("ok", "This machine", system),
        ]

    def docker() -> list[Check]:
        try:
            info.update(json.loads(hosts.docker("info", "--format", "{{json .}}", timeout=20)))
            return docker_checks(info, os.environ.get("KUBEDRYRUN_CLIENT") or "unknown")
        except Exception:
            advice = "Run docker info, and look at the permissions of the Docker socket."
            return [Check("FAIL", "Docker", "does not answer inside the engine container", advice)]

    def resources() -> list[Check]:
        there = containers()
        mac = system.startswith("macOS")
        memory = hosts.free_memory()
        total = info.get("MemTotal", 0) // 2**20 or memory
        disk = free_disk()
        text = f"{gb(disk)} free where Docker keeps its data"
        if host := int(os.environ.get("KUBEDRYRUN_HOST_DISK") or 0):  # the disk of Docker Desktop grows on this one
            disk, text = min(disk, host), f"{text}, {gb(host)} free on the Mac itself"
        largest = max(sum(hosts.room(exam, name) for name in (*exam.hosts, *exam.own_hosts)) for exam in exams)
        inotify = hosts.free_inotify(largest)
        image = bool(hosts.docker("image", "ls", "-q", f"{hosts.PREFIX}node", timeout=20))
        machine = Machine(host_states(there), memory, total, disk, inotify, image, mac)
        return [
            Check("ok", "Memory", f"{gb(memory)} free of {gb(total)}"),
            Check("ok", "Disk", text),
            Check("ok", "inotify", f"at least {largest} more instances")
            if inotify >= largest
            else Check("warn", "inotify", f"only {inotify} more instances", hosts.MORE_INOTIFY),
            one_question(exams, machine),
            *(exam_room(exam, machine) for exam in exams),
        ]

    def state() -> list[Check]:
        known = [name for exam in exams for name in (*exam.hosts, *exam.own_hosts)]
        return [*clusters(containers(), known), unfinished()]

    sections = [
        ("Versions", attempt("Versions", about)),
        ("Docker", docker()),
        ("Room", attempt("Room", resources)),
        ("Clusters and exam", attempt("Clusters", state)),
        ("Network", attempt("Network", lambda: network(sites(hosts.versions()["REGISTRY"]), reach))),
    ]
    print(render(sections), end="")
    return int(any(check.level == "FAIL" for _, found in sections for check in found))
