"""A scenario that breaks its cluster gets one of its own: `own_cluster` in its meta.yaml, `own_hosts` in the exam."""

from dataclasses import replace

import pytest

from fakes import FakeHost
from kubedryrun import Problem, cli, exams as exams_module, hosts, prove, reset, session, snapshot, start, state
from kubedryrun.exams import load_exam
from kubedryrun.grade import Grade, Result
from kubedryrun.hosts import Done
from kubedryrun.lint import lint
from kubedryrun.pick import pick
from kubedryrun.progress import fingerprint
from kubedryrun.prove import Step
from kubedryrun.scenarios import find
from kubedryrun.session import Session
from test_pick import an_exam, names, some

EXAM, META = "demo/exam.yaml", "demo/kettle/boil-water/meta.yaml"


@pytest.fixture
def own(exams, change):
    """boil-water breaks its cluster, and the made-up exam has two for that."""
    change(EXAM, "hosts: [tea01, tea02]", "hosts: [tea01, tea02]\nown_cluster: with-worker\nown_hosts: [tea03, tea04]")
    change(META, "minutes: 3", "minutes: 3\nown_cluster: true")
    return exams


def broken(*args, **options):
    return [replace(scenario, own_cluster=True) for scenario in some(*args, **options)]


def test_an_exam_has_another_layout_for_its_own_hosts(own):
    exam = load_exam("demo", own)
    assert (exam.hosts, exam.own_hosts) == (["tea01", "tea02"], ["tea03", "tea04"])
    assert [exam.layout(name) for name in ("tea01", "tea03")] == ["single-node", "with-worker"]


def test_a_scenario_is_tried_on_the_first_host_of_its_kind(own):
    exam = load_exam("demo", own)
    assert exam.host_for(find("boil-water", own)) == "tea03"
    assert exam.host_for(find("serve-tea", own)) == "tea01"


def test_an_exam_may_have_no_own_hosts(exams):
    exam = load_exam("demo", exams)
    assert exam.own_hosts == [] and exam.layout("tea01") == "single-node"


@pytest.mark.parametrize(
    "old, new, expected",
    [
        ("own_cluster: with-worker\n", "", r"exam.yaml:\d+: 'own_hosts' needs a layout for them: 'own_cluster'"),
        ("own_hosts: [tea03, tea04]\n", "", r"exam.yaml:\d+: 'own_cluster' needs the names of the hosts: 'own_hosts'"),
        ("[tea03, tea04]", "[tea02, tea03]", r"exam.yaml:\d+: 'tea02' is in 'hosts' and in 'own_hosts'"),
    ],
)
def test_a_mistake_in_the_exam_is_named(own, change, old, new, expected):
    change(EXAM, old, new)
    with pytest.raises(Problem, match=expected):
        load_exam("demo", own)


def test_lint_knows_that_an_exam_has_no_clusters_for_it(exams, change):
    change(META, "minutes: 3", "minutes: 3\nown_cluster: true")
    (found,) = map(str, lint(["boil-water"], exams))
    assert found == f"{exams}/{META}:5: error: the exam 'demo' has no 'own_hosts', so it cannot give a scenario its own cluster"


def test_lint_knows_that_the_other_exam_has_none(cafe, own):
    (found,) = map(str, lint(["boil-water"], cafe))
    assert found.endswith("error: the exam 'cafe' has no 'own_hosts', so it cannot give a scenario its own cluster")


# --- picking ---


def tea(**weights):
    return replace(an_exam(**weights), own_cluster="with-worker", own_hosts=["own-one", "own-two"])


def test_every_broken_cluster_has_one_task():
    exam = tea(a=50, b=50)
    for seed in range(20):
        tasks = pick(exam, some("a", 6) + broken("b", 6), {}, seed, 8)
        hosts = {task.host for task in tasks if task.scenario.own_cluster}
        assert hosts == {"own-one", "own-two"} and len(tasks) == 8
        shared = [task.host for task in tasks if not task.scenario.own_cluster]
        assert shared == ["one", "two"] * 3


def test_an_exam_is_shorter_if_there_are_only_broken_clusters():
    assert len(pick(tea(a=100), broken("a", 5), {}, 1, 5)) == 2


def test_the_broken_ones_are_picked_like_the_others():
    exam, scenarios = tea(a=100), broken("a", 3) + some("a", 9)[3:]
    tried = {"a-task-0": "2026-01-01"}
    for seed in range(20):
        assert "a-task-0" not in names(pick(exam, scenarios, tried, seed, 6))


def test_two_broken_ones_with_the_same_skill_only_if_nothing_else_is_left():
    exam = tea(a=100)
    scenarios = broken("a", 4, skills=2)
    for seed in range(20):
        assert len({task.scenario.skills[0] for task in pick(exam, scenarios, {}, seed, 2)}) == 2


def test_with_less_room_there_are_fewer_broken_clusters():
    exam = tea(a=50, b=50)
    tasks = pick(replace(exam, own_hosts=["own-one"]), some("a", 6) + broken("b", 6), {}, 1, 8)
    assert [task.host for task in tasks if task.scenario.own_cluster] == ["own-one"]


# --- the machine may be too small ---


@pytest.mark.parametrize(
    "free, running, expected",
    [
        (9000, [], 2),
        (4400, [], 2),
        (4399, [], 1),  # 2 x 1300 for the shared ones, 2 x 900 for the others
        (2700, [], 0),
        (900, [], 0),
        (900, ["tea01", "tea02", "tea03"], 2),  # what runs already has its memory
        (100, ["tea01", "tea02", "tea03", "tea04"], 2),
    ],
)
def test_the_free_memory_decides_how_many_there_are(own, monkeypatch, free, running, expected):
    monkeypatch.setattr(hosts, "free_memory", lambda: free)
    monkeypatch.setattr(hosts.Host, "state", lambda self: "running" if self.name in running else None)
    assert hosts.room_for_own(load_exam("demo", own)) == expected


def test_the_free_memory_is_known():
    assert 100 < hosts.free_memory() < 10_000_000


def test_a_small_machine_gets_an_exam_with_fewer_of_them(world, own, clock, monkeypatch, capsys):
    monkeypatch.setattr(session, "room_for_own", lambda exam: 0)
    small = Session.new("demo", seed=1, clock=clock)
    assert "boil-water" not in {task.scenario.name for task in small.tasks} and len(small.tasks) == 2
    assert "This machine has memory for 0 of 2 clusters that a task may break" in capsys.readouterr().err
    assert small.exam.own_hosts == ["tea03", "tea04"]


def test_an_own_cluster_needs_more_inotify_instances(own, monkeypatch):
    monkeypatch.setattr(hosts, "node_image", lambda exam: "image")
    monkeypatch.setattr(hosts, "free_inotify", lambda needed: 100)
    monkeypatch.setattr(hosts.Host, "state", lambda self: None)
    with pytest.raises(Problem, match="needs 160 more inotify instances"):
        hosts.ensure_all(load_exam("demo", own), ["tea01", "tea03"])


# --- resetting it ---


@pytest.fixture
def machines(monkeypatch):
    """Notes what is done to a host. `fails` makes the saved state useless."""
    done = []

    def restore(host):
        done.append("restore")
        return not machines.fails

    machines = type("Machines", (), {"done": done, "fails": False})
    monkeypatch.setattr(reset, "restore", restore)
    monkeypatch.setattr(reset, "clear_host", lambda host: done.append("clear") or [])
    monkeypatch.setattr(reset, "rebuild", lambda exam, host: done.append("rebuild"))
    return machines


def test_an_own_cluster_is_put_back_before_anybody_asks_it_something(own, machines):
    assert reset.reset_host(load_exam("demo", own), FakeHost("tea03")) == "clean"
    assert machines.done == ["restore", "clear"]


def test_it_is_built_again_only_if_that_does_not_help(own, machines):
    machines.fails = True
    assert reset.reset_host(load_exam("demo", own), FakeHost("tea03")) == "rebuilt"
    assert machines.done == ["restore", "rebuild"]


def test_a_shared_cluster_is_only_cleaned(own, machines):
    assert reset.reset_host(load_exam("demo", own), FakeHost("tea01")) == "clean"
    assert machines.done == ["clear"]


# --- starting it ---


def test_a_broken_api_server_is_not_asked_for_all_its_objects(monkeypatch):
    """It may accept a connection and then say nothing, so every question takes ten seconds."""
    asked = []
    monkeypatch.setattr(snapshot, "objects", lambda host: asked.append(host) or {})
    host = FakeHost("tea03")
    host.nodes = ["tea03", "tea03-worker"]
    host.run = lambda script, **options: Done(1, "", "no answer") if "readyz" in script else Done(0, "a file", "")
    broken = state.footprint(host)
    assert asked == [] and broken == state.footprint(host)
    host.run = lambda script, **options: Done(0, "a file", "")
    assert state.footprint(host) != broken and asked == [host]


def test_pods_get_ready_before_the_setup_breaks_the_cluster(own, monkeypatch):
    folder = own / "demo/kettle/boil-water"
    (folder / "setup.yaml").write_text("kind: Pod\n")
    (folder / "setup.sh").write_text("systemctl stop kubelet\n")
    done = []

    class Host:
        def do(self, script, **options):
            return ""

        def run(self, script, **options):
            done.append("break" if "systemctl" in script else "apply")
            return type("Done", (), {"code": 0})

    monkeypatch.setattr(start, "settle", lambda host, scenario: done.append("settle"))
    start.start(Host(), find("boil-water", own))
    assert done == ["apply", "settle", "break"]


# --- in an exam ---


@pytest.fixture
def running(world, own, clock):
    running = Session.new("demo", seed=1, clock=clock)
    running.start()
    return running


def test_the_exam_has_a_host_for_it(running, world):
    where = {task.scenario.name: task.host for task in running.tasks}
    assert where["boil-water"] == "tea03" and set(running.hosts) == set(where.values())


def test_resetting_it_puts_back_its_whole_cluster_and_the_clock_waits(running, world, clock, monkeypatch):
    def slow(exam, host):
        clock.now += 40
        world.append(("reset", host.name))

    monkeypatch.setattr(session, "reset_host", slow)
    monkeypatch.setattr(session, "reset_scenario", lambda *a: pytest.fail("the cluster may not answer at all"))
    (task,) = (task for task in running.tasks if task.scenario.own_cluster)
    world.clear()
    assert running.reset(task.number) == []
    assert world == [("reset", "tea03"), ("start", "tea03", "boil-water")]
    assert task.resets == 1 and running.seconds_left() == 30 * 60 * len(running.tasks) // 2


def test_going_on_does_not_wait_for_a_broken_cluster(running, monkeypatch):
    asked = {}
    monkeypatch.setattr(session, "wake", lambda name, broken=False: asked.update({name: broken}) or FakeHost(name))
    session.load().connect()
    assert asked["tea03"] is True and [broken for name, broken in asked.items() if name != "tea03"] == [False]


# --- the commands ---


@pytest.fixture
def commands(own, monkeypatch):
    monkeypatch.setattr(exams_module, "EXAMS", own)
    monkeypatch.setattr("kubedryrun.hosts.ensure", lambda exam, name: FakeHost(name))
    return own


def test_test_uses_the_host_that_fits(commands, monkeypatch, capsys):
    monkeypatch.setattr("kubedryrun.prove.prove", lambda exam, host, scenario: [Step(True, host.name)])
    assert cli.main(["test", "boil-water", "serve-tea"]) == 0
    assert capsys.readouterr().out.split()[:6] == ["boil-water", "ok", "tea03", "serve-tea", "ok", "tea01"]


def test_together_leaves_it_out(commands, monkeypatch, capsys):
    monkeypatch.setattr(
        "kubedryrun.prove.together", lambda exam, host, scenarios: [Step(True, host.name, " ".join(sorted(s.name for s in scenarios)))]
    )
    assert cli.main(["test", "--together"]) == 0
    out = capsys.readouterr().out
    assert "tea01" in out and "pour-water serve-tea" in out
    assert "boil-water needs a cluster of its own, so it is not part of this" in out
    assert out.endswith("\n2 scenarios, all proven\n")


def test_reset_puts_back_the_whole_cluster(commands, monkeypatch, capsys):
    done = []
    monkeypatch.setattr(reset, "reset_host", lambda exam, host: done.append(host.name))
    monkeypatch.setattr(reset, "start", lambda host, scenario: done.append(scenario.name))
    monkeypatch.setattr("kubedryrun.grade.grade", lambda host, scenario, wait: Grade([Result(False, 4, "all", "")], 4))
    assert cli.main(["reset", "boil-water"]) == 0
    assert done == ["tea03", "boil-water"]
    assert capsys.readouterr().out == "boil-water starts again on tea03.\n"


class Recorder:
    """Writes down what runs on it, and for how long it may run."""

    name = "tea03"

    def __init__(self, code=0):
        self.code, self.scripts = code, {}

    def run(self, script, timeout=60, **options):
        self.scripts[script.splitlines()[-1]] = timeout
        return Done(self.code, "", "")

    def do(self, script, **options):
        self.scripts["namespace"] = 60
        return ""


def test_slow_downloads_get_more_time_and_come_first(own):
    scenario = find("boil-water", own)
    (scenario.path / "prepare.sh").write_text("curl water\n")
    (scenario.path / "setup.sh").write_text("break it\n")
    host = Recorder()
    start.start(host, scenario)
    assert list(host.scripts.items()) == [("curl water", 600), ("namespace", 60), ("break it", 120)]


def test_a_download_that_takes_too_long_is_named(own):
    scenario = find("boil-water", own)
    (scenario.path / "prepare.sh").write_text("curl water\n")
    with pytest.raises(Problem, match="prepare.sh: took longer than ten minutes"):
        start.start(Recorder(code=124), scenario)


def test_a_scenario_on_a_shared_cluster_may_download_something_too(own, change):
    (own / "demo/kettle/boil-water/prepare.sh").write_text("curl -s water\n")
    assert [str(f) for f in lint(["boil-water"], own)] == []
    change(META, "own_cluster: true", "own_cluster: false")
    assert [str(f) for f in lint(["boil-water"], own)] == []


def test_what_is_prepared_is_part_of_the_task(own):
    before = fingerprint(find("boil-water", own))
    (own / "demo/kettle/boil-water/prepare.sh").write_text("curl water\n")
    assert fingerprint(find("boil-water", own)) != before


@pytest.mark.parametrize("name, seconds, text", [("boil-water", 300, "five"), ("serve-tea", 120, "two")])
def test_an_answer_that_repairs_a_cluster_may_take_longer(own, monkeypatch, name, seconds, text):
    for function in ("reset_host", "start", "clear_host", "damage"):
        monkeypatch.setattr(prove, function, lambda *args, **options: "")
    monkeypatch.setattr(prove, "grade", lambda *args, **options: Grade([Result(False, 4, "all", "")], 4))
    scenario, host = find(name, own), Recorder(code=124)
    steps = {step.name: step.text for step in prove.prove(load_exam("demo", own), host, scenario)}
    assert set(host.scripts.values()) == {seconds}
    assert steps["solution.sh"] == f"stopped: took longer than {text} minutes"
