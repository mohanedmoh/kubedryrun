from kubedryrun import snapshot
from kubedryrun.snapshot import Name


def item(kind="ConfigMap", name="water", namespace="kettle", api="v1", **more):
    meta = {"name": name, "uid": "1", "resourceVersion": "7", "managedFields": [], **more.pop("metadata", {})}
    return {"apiVersion": api, "kind": kind, "metadata": meta | ({"namespace": namespace} if namespace else {}), **more}


def test_an_object_is_known_by_group_kind_namespace_and_name():
    found = snapshot.read([item(), item("Deployment", "web", api="apps/v1"), item("Namespace", "kettle", None)])
    assert list(found) == [
        Name("", "ConfigMap", "kettle", "water"),
        Name("apps", "Deployment", "kettle", "web"),
        Name("", "Namespace", "", "kettle"),
    ]
    assert [str(name) for name in found] == ["ConfigMap water in kettle", "Deployment web in kettle", "Namespace kettle"]


def test_what_the_cluster_changes_by_itself_does_not_count():
    later = item(status={"x": 1}, metadata={"resourceVersion": "8", "generation": 2})
    assert snapshot.checksums(snapshot.read([item()])) == snapshot.checksums(snapshot.read([later]))
    assert snapshot.checksums(snapshot.read([item()])) != snapshot.checksums(snapshot.read([item(data={"a": "b"})]))


def test_objects_that_only_follow_others_are_left_out():
    owned = item("Pod", metadata={"ownerReferences": [{"kind": "ReplicaSet"}]})
    follows = item("APIService", "v1.x", None, metadata={"labels": {"kube-aggregator.kubernetes.io/automanaged": "true"}})
    token = item("Secret", "bootstrap-token-abcdef", "kube-system")
    assert snapshot.read([owned, follows, token, item("ConfigMap", "cluster-info", "kube-public")]) == {}


def test_differences_are_named():
    before = {Name("", "ConfigMap", "a", "same"): "1", Name("", "ConfigMap", "a", "other"): "1", Name("", "Pod", "a", "old"): "1"}
    after = {Name("", "ConfigMap", "a", "same"): "1", Name("", "ConfigMap", "a", "other"): "2", Name("", "Pod", "a", "new"): "1"}
    assert snapshot.differences(before, after) == ["new: Pod new in a", "missing: Pod old in a", "changed: ConfigMap other in a"]
