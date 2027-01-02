import subprocess
import time

import pytest

from kubedryrun import hosts


def container_id(host):
    return subprocess.run(["docker", "inspect", "-f", "{{.Id}}", host.container], capture_output=True, text=True).stdout


def test_a_second_ensure_reuses_the_cluster(exam, host):
    before = container_id(host)
    assert hosts.ensure(exam, "tea01").container == host.container
    assert container_id(host) == before


def test_a_broken_deployment_of_a_learner_does_not_matter(exam, host):
    before = container_id(host)
    host.do("kubectl create deployment broken --image=localhost/nothing:1")
    try:
        assert host.answers(within=5)
        hosts.ensure(exam, "tea01")
    finally:
        host.do("kubectl delete deployment broken")
    assert container_id(host) == before


def test_run_gives_exit_code_and_output(host):
    done = host.run("echo out; echo err >&2; exit 3")
    assert (done.code, done.out, done.err) == (3, "out\n", "err\n")
    assert host.run("cat", stdin="grüße\n").out == "grüße\n"


def test_run_stops_a_script_that_takes_too_long(host):
    start = time.monotonic()
    assert host.run("sleep 30", timeout=1).code == 124
    assert time.monotonic() - start < 5


def test_run_can_preset_a_namespace(host):
    current = "kubectl config view --minify -o jsonpath='{..namespace}'; kubectl get --raw=/readyz"
    assert host.run(current).out == "ok"
    assert host.run(current, namespace="kettle").out == "kettleok"


def test_the_candidate_has_the_tools_of_the_exam(host):
    done = host.run("whoami; pwd; kubectl get nodes -o name; helm version; yq --version; man -w curl; vim --version", user="candidate")
    assert done.out.startswith("candidate\n/home/candidate\nnode/"), done
    assert done.code == 0, done


def test_a_logout_leaves_the_screen_as_it_is(host):
    shell = "echo exit | TERM=xterm script -qc 'env -u SHLVL bash -l' /dev/null"
    shown = host.run(shell, user="candidate").out
    assert "logout" in shown
    assert "\x1b[2J" not in shown


def test_the_shell_has_the_alias_completion_and_prompt(host):
    done = host.run("""bash -ic 'k get nodes -o name; complete -p k; echo "${PS1@P}"; sudo -i whoami' 2>/dev/null""", user="candidate")
    lines = done.out.splitlines()
    assert lines[0].startswith("node/")
    assert lines[1:] == ["complete -o default -F __start_kubectl k", "candidate@tea01:~$ ", "root"]


def test_podman_builds_an_image_without_warnings(host):
    script = "printf 'FROM busybox:1.37\\nRUN echo hi > /hi\\n' | podman build -q -t localhost/probe:1 - && podman run localhost/probe:1 cat /hi"
    done = host.run(script, user="candidate", timeout=90)
    assert done.out.endswith("hi\n"), done
    assert done.err == ""


def test_send_puts_a_folder_on_the_host(host, tmp_path):
    (tmp_path / "deep").mkdir()
    (tmp_path / "deep" / "a b.txt").write_text("grüße\n")
    tmp_path.chmod(0o700)
    host.send(tmp_path, "/opt/course/send-test")
    done = host.run("cat '/opt/course/send-test/deep/a b.txt'; echo more >> '/opt/course/send-test/deep/a b.txt'; stat -c '%U %a' /opt/course/send-test", user="candidate")
    assert (done.out, done.code) == ("grüße\ncandidate 755\n", 0), done
    host.run("rm -r /opt/course/send-test")


def test_ingress_and_node_ports_answer_on_the_host(host):
    script = """
        set -e
        kubectl create namespace nethost
        kubectl create deployment web --image=nginx:1.29-alpine
        kubectl create service nodeport web --tcp=8080:80 --node-port=30999
        kubectl create ingress web --class=nginx --rule='nethost.localhost/*=web:8080'
        kubectl rollout status deployment/web --timeout=90s
        for i in $(seq 20); do curl -sf -o /dev/null http://nethost.localhost && break; sleep 0.5; done
        curl -s -o /dev/null -w 'ingress %{http_code}\\n' http://nethost.localhost
        curl -s -o /dev/null -w 'node port %{http_code}\\n' http://localhost:30999"""
    try:
        out = host.do(script, namespace="nethost", timeout=120)
    finally:
        host.run("kubectl delete namespace nethost --ignore-not-found", timeout=120)
    assert "ingress 200" in out and "node port 200" in out, out


def test_a_gateway_answers_on_the_host(host):
    script = """
        set -e
        kubectl create namespace nethost
        kubectl create deployment web --image=nginx:1.29-alpine
        kubectl create service clusterip web --tcp=8080:80
        kubectl apply -f - <<'END'
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata: {name: web}
spec:
  gatewayClassName: traefik
  listeners: [{name: http, port: 80, protocol: HTTP}]
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata: {name: web}
spec:
  parentRefs: [{name: web}]
  hostnames: [route.nethost.localhost]
  rules: [{backendRefs: [{name: web, port: 8080}]}]
END
        kubectl rollout status deployment/web --timeout=90s
        kubectl wait gateway/web --for=condition=Programmed --timeout=20s
        for i in $(seq 20); do curl -sf -o /dev/null http://route.nethost.localhost && break; sleep 0.5; done
        curl -s -o /dev/null -w 'route %{http_code}\\n' http://route.nethost.localhost"""
    try:
        out = host.do(script, namespace="nethost", timeout=150)
    finally:
        host.run("kubectl delete namespace nethost --ignore-not-found", timeout=120)
    assert "route 200" in out, out


def test_a_gateway_with_a_host_leaves_ingresses_alone(host):
    """Traefik 3.8 gives a Gateway for all hosts more weight with every host that another one has."""
    script = """
        set -e
        kubectl create namespace nethost
        kubectl create deployment web --image=nginx:1.29-alpine
        kubectl create service clusterip web --tcp=8080:80
        kubectl create ingress web --class=nginx --rule='nethost.localhost/*=web:8080'
        kubectl apply -f - <<'END'
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata: {name: every-host}
spec:
  gatewayClassName: traefik
  listeners: [{name: http, port: 80, protocol: HTTP}]
---
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata: {name: one-host}
spec:
  gatewayClassName: traefik
  listeners: [{name: http, port: 80, protocol: HTTP, hostname: a-longer-name.nethost.localhost}]
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata: {name: web}
spec:
  parentRefs: [{name: every-host}, {name: one-host}]
  hostnames: [a-longer-name.nethost.localhost]
  rules: [{backendRefs: [{name: web, port: 8080}]}]
END
        kubectl rollout status deployment/web --timeout=90s
        kubectl wait gateway --all --for=condition=Programmed --timeout=20s
        for page in a-longer-name.nethost.localhost nethost.localhost; do
          for i in $(seq 20); do curl -sf -o /dev/null http://$page && break; sleep 0.5; done
          curl -s -o /dev/null -w "$page %{http_code}\\n" http://$page
        done"""
    try:
        out = host.do(script, namespace="nethost", timeout=150)
    finally:
        host.run("kubectl delete namespace nethost --ignore-not-found", timeout=120)
    assert out.endswith("a-longer-name.nethost.localhost 200\nnethost.localhost 200\n"), out


def test_all_tasks_of_an_exam_fit_on_the_node(host):
    """Kubernetes allows 110 Pods, and all CKA questions at once need 109."""
    assert int(host.do("kubectl get node -o jsonpath='{.items[0].status.allocatable.pods}'")) == 200


def test_network_policies_work_here(host):
    assert host.note("policies") == "yes"


def test_a_stopped_cluster_is_started_again_with_its_work(exam, host):
    host.run("echo work > /opt/course/kept; kubectl create configmap kept")
    subprocess.run(["docker", "stop", host.container], check=True, capture_output=True)
    hosts.ensure(exam, "tea01")
    host.do("kubectl get --raw /apis/metrics.k8s.io/v1beta1")  # ready means ready, not that it was before the stop
    done = host.run("cat /opt/course/kept; kubectl get configmap kept -o name; kubectl delete configmap kept; rm /opt/course/kept")
    assert done.out.startswith("work\nconfigmap/kept\n"), done


def test_no_command_enters_a_cluster_before_it_has_booted(host):
    """While one of them runs, kind does not start the kubelet."""
    subprocess.run(["docker", "stop", host.container], check=True, capture_output=True)
    host.wake()
    group = host.run("cat /proc/self/cgroup; systemctl is-system-running").out
    assert host.answers()
    assert "0::/\n" not in group and "offline" not in group, group


def test_an_add_on_that_crashed_too_often_is_started_again_at_once(host):
    """That happens after a start, because the add-ons run before the network does."""
    host.do("""
        kubectl -n local-path-storage delete pod --all
        for crash in 1 2 3; do  # after the third one Kubernetes waits 20 seconds
          until id=$(crictl ps -q --name local-path-provisioner) && [ -n "$id" ]; do sleep 0.2; done
          crictl stop --timeout 0 "$id"
        done""", timeout=90)
    assert host.answers(within=12)


def test_only_our_containers_count_as_ours(host):
    image = subprocess.run(["docker", "inspect", "-f", "{{.Image}}", host.container], capture_output=True, text=True).stdout.strip()
    subprocess.run(["docker", "create", "--name", "not-kubedryrun-x", image], check=True, capture_output=True)
    try:
        ours = hosts.ours()
    finally:
        subprocess.run(["docker", "rm", "-v", "not-kubedryrun-x"], check=True, capture_output=True)
    assert host.container in ours
    assert "not-kubedryrun-x" not in ours


@pytest.mark.slow
def test_a_changed_stamp_rebuilds_the_cluster(exam, host):
    before = container_id(host)
    host.run(f"echo old > {hosts.NOTES}/stamp")
    hosts.ensure(exam, "tea01")
    assert container_id(host) != before
