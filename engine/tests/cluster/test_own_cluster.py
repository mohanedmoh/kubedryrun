"""Clusters that a scenario may break. They have a worker, and are put back from a saved state."""

import time
from dataclasses import replace
from ipaddress import ip_address

import pytest

from kubedryrun import hosts, state
from kubedryrun.snapshot import baseline, checksums, differences, objects


@pytest.fixture(scope="module")
def exam(exam):
    return replace(exam, own_cluster="with-worker", own_hosts=["tea03"])


@pytest.fixture(scope="module")
def own(exam):
    return hosts.ensure(exam, "tea03")


def changes(host):
    return differences(baseline(host), checksums(objects(host)))


def test_it_has_a_worker_that_the_learner_can_log_in_to(own):
    assert len(own.nodes) == 2
    done = own.run("ssh worker 'whoami; cat /etc/kubedryrun/name; sudo whoami; sudo systemctl is-active kubelet'", user="candidate")
    assert done.out.split() == ["candidate", "worker", "root", "active"], done
    nodes = own.do("kubectl get nodes --no-headers | awk '{ print $2, $3 }'", user="candidate").splitlines()
    assert nodes == ["Ready", "control-plane", "Ready", "<none>"] or nodes == ["Ready control-plane", "Ready <none>"]


def test_a_second_ensure_reuses_it_even_if_it_is_broken(exam, own):
    before = own.identity()
    own.do("systemctl stop kubelet; mv /etc/kubernetes/manifests/kube-apiserver.yaml /tmp")
    begin = time.monotonic()
    assert hosts.ensure(exam, "tea03").identity() == before
    assert time.monotonic() - begin < 10
    assert state.restore(own)


@pytest.mark.parametrize(
    "damage",
    [
        "kubectl -n kube-system delete configmap coredns; kubectl create namespace new; kubectl delete node $WORKER",
        "sed -i s/2379/2399/ /etc/kubernetes/manifests/kube-apiserver.yaml; echo x > /etc/kubernetes/manifests/new.yaml",
        "rm /var/lib/kubelet/config.yaml; systemctl disable --now kubelet; echo '[broken' > /etc/containerd/config.toml",
        "kubeadm reset --force; rm -rf /etc/kubernetes; mkdir -p /var/lib/etcd-new/member; systemctl stop containerd",
        "cd /usr/bin; mkdir /var/lib/kubedryrun/bin; cp -a kubelet /var/lib/kubedryrun/bin; rm kubelet; systemctl restart kubelet",
    ],
    ids=["objects", "manifests", "kubelet", "everything", "programs"],
)
def test_whatever_is_broken_it_is_put_back(exam, own, damage):
    before = own.identity()
    own.do("echo key > /etc/ssh/candidate_keys")  # what lets the page log in
    own.run(damage, env={"WORKER": own.nodes[1]}, timeout=90)
    own.run("kubeadm reset --force; echo net.ipv4.ip_forward=0 > /etc/sysctl.d/new.conf", node=own.nodes[1], timeout=90)
    assert state.restore(own)
    assert changes(own) == [] and own.identity() == before
    assert own.do("cat /etc/ssh/candidate_keys") == "key\n"
    assert own.note("stamp") == hosts.stamp(exam, "with-worker")  # or the next use would build a new cluster
    for node in own.nodes:
        assert own.run("ls /etc/kubernetes/manifests/new.yaml /etc/sysctl.d/new.conf /var/lib/etcd-new", node=node).out == ""
    # A Pod on each node, and a name that CoreDNS must know: everything takes part in this
    own.do("""
        set -e
        kubectl create deployment web --image=busybox:1.37 --replicas=2 -- sh -c 'httpd -f -p 80 -h /etc'
        kubectl create service clusterip web --tcp=80
        kubectl rollout status deployment web --timeout=60s
        for i in $(seq 5); do kubectl exec deployment/web -- wget -qO- -T2 http://web/passwd && exit; done; exit 1""", timeout=90)


def test_a_busy_machine_may_take_its_time_to_stop_the_containers(own):
    begins = "pgrep -fx 'crictl( --timeout [0-9]+s)? stop .*'"
    freeze = f"until {begins}; do :; done; pkill -STOP -x containerd-shim; sleep 4; pkill -CONT -x containerd-shim"
    own.do(f"set -eo pipefail; ({freeze}) & {state.STOP}")
    assert state.restore(own)


def test_the_logs_of_earlier_pods_are_gone(own):
    for node in own.nodes:
        own.do("tee -a /var/log/pods/*/*/*.log <<< 'from the first try'", node=node)
    assert state.restore(own)
    for node in own.nodes:
        assert own.run("grep -rs 'from the first try' /var/log/pods /var/log/containers", node=node).out == ""


def test_a_service_that_is_new_is_stopped(own):
    """Also one whose files somebody has deleted, because its program goes on without them."""
    own.do("""
        set -e
        cd /etc/systemd/system
        for number in 1 2; do
          printf "[Service]\\nExecStart=/bin/sleep 777$number\\n[Install]\\nWantedBy=multi-user.target\\n" > new-$number.service
          systemctl enable --now new-$number.service
        done
        rm new-2.service multi-user.target.wants/new-2.service
        systemctl daemon-reload""")
    running = "pgrep -af '^/bin/sleep 777[12]$' | cut -d' ' -f2-"
    assert own.do(running).splitlines() == ["/bin/sleep 7771", "/bin/sleep 7772"]
    assert state.restore(own)
    assert own.run(running).out == ""


def test_it_is_put_back_after_its_machines_got_other_addresses(own):
    def address(node):
        return hosts.docker("inspect", "-f", "{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}", node)

    # Docker gives the lowest free address to whoever starts first
    before = {node: address(node) for node in own.nodes}
    hosts.docker("stop", *own.nodes)
    hosts.docker("start", *sorted(own.nodes, key=lambda node: ip_address(before[node]), reverse=True))
    own.boot()
    assert all(address(node) != before[node] for node in own.nodes)
    assert state.restore(own)
    assert changes(own) == []
