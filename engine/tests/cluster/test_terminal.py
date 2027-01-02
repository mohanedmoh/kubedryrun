"""The terminal of the exam page: a real ttyd, a real ssh, one real cluster."""

import asyncio
import json
import re
import subprocess

import pytest
from fastapi.testclient import TestClient
from websockets.asyncio.client import connect

from kubedryrun import hosts, terminal, web


@pytest.fixture(scope="module")
def base(host):
    yield terminal.open_terminal([host])
    terminal.close_terminal()


def on_base(command):
    return subprocess.run(["docker", "exec", terminal.BASE, "bash", "-c", command], capture_output=True, text=True)


def shown(address, typed, until):
    """Types something at the first prompt. Returns what the terminal shows, without the codes for colours."""

    async def talk():
        async with connect("ws" + address.removeprefix("http") + "ws", subprotocols=["tty"]) as ttyd:
            await ttyd.send(json.dumps({"AuthToken": "", "columns": 100, "rows": 30}))
            seen, sent = "", False
            async with asyncio.timeout(20):
                while until not in seen or not sent:
                    data = await ttyd.recv()
                    seen += data[1:].decode(errors="replace") if data[:1] == b"0" else ""
                    if "$ " in seen and not sent:
                        await ttyd.send(b"0" + typed.encode())
                        sent = True
            return seen

    return re.sub(r"\x1b(\[[0-9;?]*[a-zA-Z]|\][^\x07]*\x07)", "", asyncio.run(talk()))


def test_ssh_leads_to_the_host_and_kubectl_works_there(base):
    done = on_base("ssh tea01 'hostname; whoami; kubectl get node -o name'")
    assert done.stdout.split() == ["kubedryrun-tea01-control-plane", "candidate", "node/kubedryrun-tea01-control-plane"]


def test_there_is_no_kubectl_on_base(base):
    assert on_base("command -v kubectl").returncode == 1


def test_the_terminal_has_no_port_on_the_learners_machine(base):
    assert hosts.docker("inspect", "-f", "{{json .HostConfig.PortBindings}}", terminal.BASE) in ("{}", "null")


def test_the_page_keeps_its_address_when_the_terminal_opens(base):
    """On Linux, the published port of a container gets another number when it joins a network with IPv6."""
    networks = "{{range $name, $_ := .NetworkSettings.Networks}}{{$name}} {{end}}"
    assert hosts.docker("inspect", "-f", networks, hosts.ENGINE).split() == ["bridge"]


def test_a_cluster_cannot_type_into_the_terminal(base, host):
    secret = base.rstrip("/").rsplit("/", 1)[1]
    assert len(secret) >= 32
    code = f"curl -s -o /dev/null -w '%{{http_code}}' http://{terminal.BASE}:7681"
    assert host.do(f"{code}/").strip() == "404"
    assert host.do(f"{code}/{secret}/").strip() == "200"


def test_the_prompt_shows_where_you_are(base):
    lines = [line for line in shown(base, "ssh tea01\r", "candidate@tea01:~$ ").splitlines() if line.strip()]
    assert "candidate@base:~$ ssh tea01" in lines
    assert lines[lines.index("candidate@base:~$ ssh tea01") + 1].startswith("candidate@tea01:~$ ")  # and nothing else


def test_after_a_reload_the_same_shell_is_still_there(base):
    shown(base, "secret=tea$((40+2))\r", "tea$")
    assert "tea42" in shown(base, "echo $secret\r", "tea42")


def test_the_page_passes_the_real_terminal_on(base):
    page = web.Page(None, base, key="k")
    client = TestClient(web.create_app(page), base_url="http://localhost:8000", cookies={web.COOKIE: "k"})
    assert "<html" in client.get("/terminal/").text
    assert client.get("/terminal/token").json() == {"token": ""}
    own = {"origin": "http://localhost:8000"}
    with client.websocket_connect("ws://localhost:8000/terminal/ws", ["tty"], headers=own) as browser:
        browser.send_bytes(b'{"AuthToken": "", "columns": 100, "rows": 30}')
        assert browser.receive_bytes()
