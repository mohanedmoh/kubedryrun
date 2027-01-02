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
    before = hosts.stamp(exam, "single-node")
    assert before == hosts.stamp(exam, "single-node")
    with (repo / file).open("a") as f:
        f.write(text)
    assert hosts.stamp(exam, "single-node") != before


def test_the_stamp_changes_with_the_kubernetes_version(repo, exams, change):
    before = hosts.stamp(load_exam("demo", exams), "single-node")
    change("demo/exam.yaml", "node:v1.37.0", "node:v1.38.0")
    assert hosts.stamp(load_exam("demo", exams), "single-node") != before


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


@pytest.mark.parametrize(
    "there, recorded, ready, wanted",
    [
        (True, True, True, []),
        (False, True, True, ["pull"]),
        (False, True, False, ["pull", "build"]),
        (False, False, True, ["build"]),  # nobody has looked at what the registry has
    ],
)
def test_only_a_recorded_image_is_downloaded(monkeypatch, tmp_path, there, recorded, ready, wanted):
    asked = []

    def docker(command, *more, check=True):
        asked.append((command, *more))
        if command == "pull" and not ready:
            raise Problem("docker pull failed: manifest unknown")
        return "yes" if there or command != "image" else ""

    monkeypatch.setattr(hosts, "docker", docker)
    monkeypatch.setattr(hosts, "LOCK", tmp_path / "images.lock")
    name = f"kubedryrun-base:{hosts.checksum(ROOT / 'images/base', {'TTYD': '1'})}"
    hosts.LOCK.write_text(f"# image and digest\n{name if recorded else 'kubedryrun-base:other'} sha256:0123\n")
    assert hosts.build("base", {"TTYD": "1"}, "the terminal") == name
    assert [command for command, *_ in asked if command in ("pull", "build")] == wanted
    if wanted == ["pull"]:
        exact = f"{hosts.versions()['REGISTRY']}/kubedryrun-base@sha256:0123"
        assert ("pull", "-q", exact) in asked and ("tag", exact, name) in asked


HEAD = 'failed to resolve reference "x:1": unexpected status from HEAD request to https://x/v2/x/manifests/1: '
REQUEST = 'failed to do request: Head "https://x/v2/x/manifests/1": '


@pytest.mark.parametrize(
    "error, advice",
    [
        (HEAD + "429 Too Many Requests", "Wait a few hours"),
        ("toomanyrequests: You have reached your unauthenticated pull rate limit.", "Wait a few hours"),
        (REQUEST + "dial tcp: lookup x on 192.168.65.7:53: no such host", "could not be reached"),
        (REQUEST + "dial tcp 10.0.0.1:443: i/o timeout", "could not be reached"),
        (REQUEST + "context deadline exceeded", "could not be reached"),
        ("W: Failed to fetch http://deb.debian.org  Temporary failure resolving 'deb.debian.org'", "could not be reached"),
        (REQUEST + "tls: failed to verify certificate: x509: certificate signed by unknown authority", "company proxy"),
        ("curl: (60) SSL certificate problem: unable to get local issuer certificate", "company proxy"),
    ],
)
def test_a_failed_download_is_explained_and_keeps_its_reason(error, advice):
    first, reason = hosts.explain_download(error).split("\n", 1)
    assert advice in first and reason == error


@pytest.mark.parametrize("error", [HEAD + "401 Unauthorized", "docker.io/library/x:1: not found"])
def test_other_download_errors_are_shown_as_they_are(error):
    """The engine has no login of the learner, so it must not tell them to change theirs."""
    assert hosts.explain_download(error) == error


def test_a_failed_build_shows_the_end_of_its_log(monkeypatch, tmp_path):
    def docker(command, *more, check=True):
        if command == "build":
            log = "\n".join(f"step {n}" for n in range(100))
            raise Problem(f"docker build failed: {log}\nERROR: 429 Too Many Requests")
        return ""

    monkeypatch.setattr(hosts, "docker", docker)
    monkeypatch.setattr(hosts, "LOCK", tmp_path / "images.lock")
    hosts.LOCK.write_text("")
    with pytest.raises(Problem) as raised:
        hosts.build("base", {}, "the terminal")
    text = str(raised.value)
    assert "Wait a few hours" in text and "step 99\nERROR: 429" in text and "step 10\n" not in text
