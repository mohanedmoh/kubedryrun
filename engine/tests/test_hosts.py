import shutil

import pytest

from kubedryrun import ROOT, Problem, hosts
from kubedryrun.exams import load_exam


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """A copy of everything that goes into a cluster."""
    for name in ("images/node", "clusters"):
        shutil.copytree(ROOT / name, tmp_path / name)
    shutil.copy(ROOT / "versions.env", tmp_path)
    monkeypatch.setattr(hosts, "ROOT", tmp_path)
    return tmp_path


@pytest.mark.parametrize(
    "file, text",
    [
        ("images/node/files/etc/skel/.vimrc", "set number\n"),
        ("clusters/single-node/traefik.yaml", "# new\n"),
        ("versions.env", "HELM=v9.9.9\n"),
    ],
)
def test_the_stamp_changes_with_everything_that_goes_into_a_cluster(repo, exams, file, text):
    exam = load_exam("demo", exams)
    before = hosts.stamp(exam)
    assert before == hosts.stamp(exam)
    with (repo / file).open("a") as f:
        f.write(text)
    assert hosts.stamp(exam) != before


def test_the_stamp_changes_with_the_kubernetes_version(repo, exams, change):
    before = hosts.stamp(load_exam("demo", exams))
    change("demo/exam.yaml", "node:v1.37.0", "node:v1.38.0")
    assert hosts.stamp(load_exam("demo", exams)) != before


def test_too_few_inotify_instances_are_noticed_before_the_start(monkeypatch):
    monkeypatch.setattr(hosts, "free_inotify", lambda needed: 12)
    with pytest.raises(Problem, match="sysctl -w fs.inotify.max_user_instances=512"):
        hosts.check_room(64)
    hosts.check_room(12)


def test_two_new_clusters_need_room_for_both(monkeypatch, exams):
    monkeypatch.setattr(hosts, "node_image", lambda exam: "image")
    monkeypatch.setattr(hosts, "ensure", lambda exam, name: pytest.fail("there is no room for it"))
    monkeypatch.setattr(hosts, "free_inotify", lambda needed: min(needed, 100))
    monkeypatch.setattr(hosts.Host, "state", lambda self: None)
    with pytest.raises(Problem, match="needs 128 more inotify instances"):
        hosts.ensure_all(load_exam("demo", exams), ["tea01", "tea02"])


def test_a_cluster_that_is_there_needs_no_more_room(monkeypatch, exams):
    monkeypatch.setattr(hosts, "node_image", lambda exam: "image")
    monkeypatch.setattr(hosts, "ensure", lambda exam, name: hosts.Host(name))
    monkeypatch.setattr(hosts, "free_inotify", lambda needed: min(needed, 70))
    monkeypatch.setattr(hosts.Host, "state", lambda self: "running" if self.name == "tea01" else None)
    assert set(hosts.ensure_all(load_exam("demo", exams), ["tea01", "tea02"])) == {"tea01", "tea02"}


@pytest.mark.parametrize(
    "output, expected",
    [
        ("ERROR: write /x: no space left on device\nmore", "The disk is full"),
        ("failed to create fsnotify watcher: too many open files", "max_user_instances=512"),
        ("Starting\nERROR: something new", "ERROR: something new"),
    ],
)
def test_a_failed_start_names_the_likely_cause(output, expected):
    assert expected in hosts.explain(output)
