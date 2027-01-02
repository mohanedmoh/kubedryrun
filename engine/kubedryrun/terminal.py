"""The terminal of the exam page. It runs on "base", the machine on which an exam starts.

It has no port on the learner's machine. It joins the network of the engine, and the page passes everything on.
"""

import secrets

from .hosts import NETWORK, Host, build, docker, tools
from .steps import step

BASE = "kubedryrun-base"
ENGINES = "bridge"  # the network in which Docker starts the engine
PORT = "7681"

# dtach keeps the shell alive when the page reloads, and draws the screen again
SHELL = ["dtach", "-A", "/tmp/shell", "-z", "-r", "ctrl_l", "bash", "-l"]


def open_terminal(hosts: list[Host]) -> str:
    """Starts base and lets it log in to the hosts. Returns the address of its terminal, as the engine sees it."""
    image = base_image()
    step("terminal", "Starting it")
    close_terminal()
    secret = secrets.token_urlsafe(32)  # clusters and other containers reach it too, and must not type into the shell
    server = ["ttyd", "--port", PORT, "--writable", "--base-path", f"/{secret}"]
    server += ["--client-option", "fontSize=15", "--client-option", "disableLeaveAlert=true"]
    server += ["--client-option", "disableResizeOverlay=true"]
    docker("run", "--detach", "--init", "--name", BASE, "--hostname", "base", "--network", NETWORK, image, *server, *SHELL)
    # Not the other way round: when the engine joins a network, Docker may give the page another port
    docker("network", "connect", ENGINES, BASE)
    address = docker("inspect", "-f", f"{{{{.NetworkSettings.Networks.{ENGINES}.IPAddress}}}}", BASE)

    docker("exec", BASE, "sh", "-c", "ssh-keygen -q -t ed25519 -N '' -f ~/.ssh/id_ed25519")
    for host in hosts:
        let_in(host)
    step("terminal", "Ready", ready=True)
    return f"http://{address}:{PORT}/{secret}/"


def base_image() -> str:
    return build("base", tools("TTYD"), "the terminal")


def let_in(host: Host) -> None:
    """Allows base to log in. A new cluster does not know it yet."""
    key = docker("exec", BASE, "cat", "/home/candidate/.ssh/id_ed25519.pub")
    host.do("cat > /etc/ssh/candidate_keys", stdin=key + "\n")


def close_terminal() -> None:
    docker("rm", "--force", BASE, check=False)
