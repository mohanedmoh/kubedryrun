import pytest

from kubedryrun import reset
from kubedryrun.snapshot import Name

ORIGINAL = {
    Name("", "Namespace", "", "default"): "1",
    Name("", "Namespace", "", "kube-system"): "1",
    Name("rbac.authorization.k8s.io", "ClusterRole", "", "admin"): "1",
}


@pytest.mark.parametrize(
    "name, mine",
    [
        (Name("", "Namespace", "", "tea"), True),
        (Name("", "ConfigMap", "tea", "water"), True),
        (Name("", "ConfigMap", "default", "tea-config"), True),
        (Name("rbac.authorization.k8s.io", "ClusterRole", "", "tea-reader"), True),
        (Name("rbac.authorization.k8s.io", "ClusterRole", "", "tea:reader"), True),
        (Name("apiextensions.k8s.io", "CustomResourceDefinition", "", "cups.tea.example.com"), True),
        (Name("", "ConfigMap", "default", "water"), False),
        (Name("rbac.authorization.k8s.io", "ClusterRole", "", "teapot"), False),
        (Name("rbac.authorization.k8s.io", "ClusterRole", "", "green-tea"), False),
        (Name("", "ConfigMap", "cups", "tea"), False),  # in the namespace of another task
        (Name("", "Namespace", "", "tea-guests"), True),
        (Name("", "ConfigMap", "tea-guests", "water"), True),  # a second namespace of the same task
        (Name("", "ConfigMap", "teapot", "water"), False),
    ],
)
def test_what_belongs_to_a_scenario(name, mine):
    assert reset.belongs(name, {}, "tea", ORIGINAL) is mine


def test_an_object_of_the_original_cluster_never_belongs_to_a_scenario():
    assert not reset.belongs(Name("rbac.authorization.k8s.io", "ClusterRole", "", "admin"), {}, "admin", ORIGINAL)
    assert reset.belongs(Name("", "Namespace", "", "admin"), {}, "admin", ORIGINAL)


def test_a_volume_belongs_to_the_scenario_of_its_claim():
    volume = Name("", "PersistentVolume", "", "pvc-1")
    assert reset.belongs(volume, {"spec": {"claimRef": {"namespace": "tea"}}}, "tea", ORIGINAL)
    assert reset.belongs(volume, {"spec": {"claimRef": {"namespace": "tea-guests"}}}, "tea", ORIGINAL)
    assert not reset.belongs(volume, {"spec": {"claimRef": {"namespace": "cups"}}}, "tea", ORIGINAL)


def test_strange_names_stay_names():
    """Roles may have almost any character in their name."""
    scripts = []

    class FakeHost:
        def run(self, script, **options):
            scripts.append(script)

    role = Name("rbac.authorization.k8s.io", "ClusterRole", "", "tea; touch /x")
    reset.delete(FakeHost(), {role: {"metadata": {}}})
    assert "ClusterRole.rbac.authorization.k8s.io 'tea; touch /x' " in scripts[0]
