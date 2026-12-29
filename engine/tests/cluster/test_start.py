import dataclasses

import pytest

from kubedryrun import Problem, reset
from kubedryrun.scenarios import find
from kubedryrun.start import start


@pytest.fixture
def clean(host):
    assert reset.clear_host(host) == []
    return host


def test_a_scenario_starts_with_a_namespace_a_folder_and_ready_pods(clean, demo):
    start(clean, demo("serve-tea"))
    assert clean.do("kubectl get pod pot -o jsonpath='{.status.phase}'", namespace="teatable") == "Running"
    clean.do("touch /opt/course/teatable/mine", user="candidate")


def test_files_are_there_before_setup_runs(clean, exams):
    folder = exams / "demo/kettle/pour-water"
    (folder / "files").mkdir()
    (folder / "files/recipe.txt").write_text("hot\n")
    (folder / "setup.sh").write_text("kubectl create configmap recipe --from-file=/opt/course/pouring/recipe.txt\n")
    start(clean, find("pour-water", exams))
    assert clean.do("kubectl get cm recipe -o jsonpath='{.data.recipe\\.txt}'", namespace="pouring") == "hot\n"


def test_a_broken_setup_says_what_failed(clean, exams):
    (exams / "demo/kettle/pour-water/setup.sh").write_text("kubectl get cm nothing\necho 'too late'\n")
    with pytest.raises(Problem, match=r'setup.sh: .*configmaps "nothing" not found'):
        start(clean, find("pour-water", exams))


def test_pods_that_never_get_ready_are_an_error_unless_it_is_on_purpose(clean, exams, monkeypatch):
    monkeypatch.setattr("kubedryrun.start.SETTLES", 8)
    (exams / "demo/kettle/pour-water/setup.sh").write_text("kubectl run cup --image=busybox:1.37 -- cat /nothing\n")
    pour = find("pour-water", exams)
    with pytest.raises(Problem, match="Pod cup is not ready.*starts_broken"):
        start(clean, pour)
    reset.clear_scenario(clean, "pouring")
    start(clean, dataclasses.replace(pour, starts_broken=True))
    assert "can't open '/nothing'" in clean.do("kubectl logs cup", namespace="pouring")
