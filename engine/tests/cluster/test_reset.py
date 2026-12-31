import json
import time

import pytest

from kubedryrun import reset, snapshot
from kubedryrun.start import start

# Everything a scenario called "zoo" could leave behind, inside and outside its namespace
ZOO = """
kubectl create namespace zoo
kubectl create configmap plain --from-literal=a=b
kubectl create secret generic secret --from-literal=a=b
kubectl create quota quota --hard=pods=10
kubectl create serviceaccount keeper
kubectl create deployment web --image=busybox:1.37 --replicas=2 -- sleep 3600
kubectl expose deployment web --port=80
kubectl create ingress web --class=nginx --rule='zoo.localhost/*=web:80'
kubectl create cronjob tick --image=busybox:1.37 --schedule='* * * * *' -- date
kubectl create clusterrole zoo-reader --verb=get --resource=pods
kubectl create clusterrolebinding zoo-reader --clusterrole=zoo-reader --serviceaccount=zoo:keeper
kubectl create priorityclass zoo-high --value=1000
kubectl apply -f - <<'END'
apiVersion: apiextensions.k8s.io/v1
kind: CustomResourceDefinition
metadata: {name: animals.zoo.example.com}
spec:
  group: zoo.example.com
  scope: Namespaced
  names: {plural: animals, singular: animal, kind: Animal}
  versions: [{name: v1, served: true, storage: true, schema: {openAPIV3Schema: {type: object, x-kubernetes-preserve-unknown-fields: true}}}]
---
apiVersion: v1
kind: PersistentVolume
metadata: {name: zoo-volume}
spec: {capacity: {storage: 10Mi}, accessModes: [ReadWriteOnce], hostPath: {path: /opt/course/zoo}, storageClassName: manual}
---
apiVersion: apps/v1
kind: StatefulSet
metadata: {name: db}
spec:
  serviceName: db
  selector: {matchLabels: {app: db}}
  template:
    metadata: {labels: {app: db}}
    spec: {containers: [{name: c, image: "busybox:1.37", command: [sleep, "3600"], volumeMounts: [{name: data, mountPath: /data}]}]}
  volumeClaimTemplates: [{metadata: {name: data}, spec: {accessModes: [ReadWriteOnce], resources: {requests: {storage: 10Mi}}}}]
END
kubectl wait --for=condition=Established crd/animals.zoo.example.com
printf 'apiVersion: zoo.example.com/v1\\nkind: Animal\\nmetadata: {name: lion}\\n' | kubectl apply -f -
kubectl rollout status deployment/web --timeout=60s
kubectl rollout status statefulset/db --timeout=60s
"""


@pytest.fixture
def clean(exam, host):
    """A host in its original state, before and after the test."""
    assert reset.clear_host(host) == []
    yield host
    assert reset.clear_host(host) == []


@pytest.fixture
def no_rebuild(monkeypatch):
    """Building a cluster takes minutes and has its own test, so here it is only noted."""
    built = []
    monkeypatch.setattr(reset, "rebuild", lambda exam, host: built.append(host.name))
    return built


def state(host, namespace):
    """All objects of a namespace with their versions, and the files of its scenario."""
    objects = host.do(f"kubectl -n {namespace} get cm,secret,sa,pod -o json")
    files = host.do(f"find /opt/course/{namespace} -type f -printf '%p %T@ %s\\n'")
    return {(o["kind"], o["metadata"]["name"], o["metadata"]["uid"]) for o in json.loads(objects)["items"]}, files


def test_an_unused_cluster_shows_no_changes(exam, clean, no_rebuild):
    assert snapshot.differences(snapshot.baseline(clean), snapshot.checksums(snapshot.objects(clean))) == []
    begin = time.monotonic()
    assert reset.reset_host(exam, clean) == "clean"
    assert time.monotonic() - begin < 10
    assert no_rebuild == []


def test_everything_a_scenario_leaves_behind_is_removed(exam, clean, no_rebuild):
    clean.do(ZOO, namespace="zoo", timeout=150)
    clean.do("kubectl run stray --image=busybox:1.37 -- sleep 3600; mkdir /opt/course/zoo; touch /opt/course/zoo/a")
    clean.do("echo x > ~/notes; printf 'FROM busybox:1.37\\n' | podman build -q -t localhost/zoo:1 -", user="candidate")
    kinds = {name.kind for name in snapshot.objects(clean) if name not in snapshot.baseline(clean)}
    assert len(kinds) >= 18, kinds
    begin = time.monotonic()
    assert reset.reset_host(exam, clean) == "clean"
    assert time.monotonic() - begin < 45
    left = clean.do("ls -A /opt/course /var/local-path-provisioner; ls /home/candidate")
    assert left.split() == ["/opt/course:", "/var/local-path-provisioner:"]
    assert clean.do("podman images -q", user="candidate") == ""
    assert clean.do("kubectl get nodes -o name", user="candidate").startswith("node/")


def test_a_container_that_hangs_while_it_starts_does_not_hold_up_a_reset(clean, no_rebuild):
    freeze = "until p=$(pgrep -of '^runc init') && kill -STOP $p && pgrep -f '^runc init'; do :; done"
    clean.do(f"kubectl create namespace zoo; ({freeze}) & kubectl run cage --image=busybox:1.37; wait", namespace="zoo")
    assert "runc init" in clean.do("ps -eo stat,args | grep '^T'")
    assert reset.clear_host(clean) == []


def test_a_reset_only_stops_programs_of_the_learner(clean):
    """The learner has the user ID 1000 on the node, and containers often use the same one."""
    metrics = "kubectl -n kube-system get pod -l k8s-app=metrics-server -o jsonpath='{..restartCount}'"
    before = clean.do(metrics)
    clean.do("(sleep 500 >/dev/null 2>&1 &)", user="candidate")
    assert reset.clear_host(clean) == []
    assert clean.run("pgrep -u candidate -x sleep").out == ""
    clean.do("kubectl get --raw /apis/metrics.k8s.io/v1beta1")
    assert clean.do(metrics) == before


def test_an_object_that_refuses_to_go_leads_to_a_new_cluster(exam, clean, no_rebuild, monkeypatch):
    monkeypatch.setattr(reset, "PATIENCE", 3)
    clean.do("kubectl create cm stays; kubectl patch cm stays -p '{\"metadata\":{\"finalizers\":[\"example.com/stay\"]}}'")
    try:
        assert reset.reset_host(exam, clean) == "rebuilt"
    finally:
        clean.do("kubectl patch cm stays -p '{\"metadata\":{\"finalizers\":null}}'")
    assert no_rebuild == ["tea01"]


def test_a_changed_original_object_leads_to_a_new_cluster(exam, clean, no_rebuild, monkeypatch):
    monkeypatch.setattr(reset, "HEALS", 2)
    clean.do("kubectl -n kube-system get cm coredns -o json | jq 'del(.metadata.resourceVersion)' > /root/coredns.json")
    clean.do("kubectl -n kube-system patch cm coredns -p '{\"data\":{\"new\":\"x\"}}'")
    try:
        assert reset.clear_host(clean) == ["changed: ConfigMap coredns in kube-system"]
        assert reset.reset_host(exam, clean) == "rebuilt"
    finally:
        clean.do("kubectl replace -f /root/coredns.json")
    assert no_rebuild == ["tea01"]


def test_resetting_one_scenario_leaves_the_others_alone(clean, demo):
    boil, pour = demo("boil-water"), demo("pour-water")
    start(clean, boil)
    start(clean, pour)
    clean.do(boil.solutions[0].read_text(), user="candidate")
    clean.do("kubectl create clusterrole kettle-reader --verb=get --resource=pods; kubectl create clusterrole pouring-reader --verb=get --resource=pods")
    clean.do(pour.solutions[0].read_text(), user="candidate")
    before = state(clean, "pouring")
    assert "litres.txt" in before[1]

    assert reset.reset_scenario(clean, boil, others=["pouring"]) == []
    assert clean.run("kubectl -n kettle get cm water").code == 1
    assert clean.do("kubectl get clusterrole -o name | grep -E '(kettle|pouring)-reader'").split() == ["clusterrole.rbac.authorization.k8s.io/pouring-reader"]
    assert state(clean, "pouring") == before


def test_strays_are_listed_and_not_deleted(clean, demo):
    clean.do("kubectl create cm stray")
    assert reset.reset_scenario(clean, demo("boil-water")) == ["ConfigMap stray in default"]
    clean.do("kubectl get cm stray")


@pytest.mark.parametrize("space", ["kettle", "kettle-guests"])
def test_a_blocked_object_in_a_namespace_of_the_task_is_removed_anyway(clean, demo, monkeypatch, space):
    monkeypatch.setattr(reset, "PATIENCE", 20)
    boil = demo("boil-water")
    start(clean, boil)
    clean.run(f"kubectl create namespace {space}")
    clean.do("kubectl create cm stays; kubectl patch cm stays -p '{\"metadata\":{\"finalizers\":[\"example.com/stay\"]}}'", namespace=space)
    assert reset.reset_scenario(clean, boil) == []
    assert clean.run(f"kubectl -n {space} get cm stays").code == 1


def test_a_reset_that_gets_stuck_asks_instead_of_rebuilding(clean, demo, no_rebuild, monkeypatch):
    monkeypatch.setattr(reset, "PATIENCE", 3)
    boil = demo("boil-water")
    start(clean, boil)
    clean.do("kubectl create clusterrole kettle-x --verb=get --resource=pods; kubectl patch clusterrole kettle-x -p '{\"metadata\":{\"finalizers\":[\"example.com/stay\"]}}'")
    try:
        with pytest.raises(reset.Stuck, match="ClusterRole kettle-x"):
            reset.reset_scenario(clean, boil)
    finally:
        clean.do("kubectl patch clusterrole kettle-x -p '{\"metadata\":{\"finalizers\":null}}'")
    assert no_rebuild == []


def test_the_namespace_admin_does_not_endanger_the_role_admin(clean):
    clean.do("kubectl create namespace admin")
    reset.clear_scenario(clean, "admin")
    assert clean.run("kubectl get namespace admin").code == 1
    clean.do("kubectl get clusterrole admin")
