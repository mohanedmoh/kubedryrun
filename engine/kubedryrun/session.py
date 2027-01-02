"""An exam that is being taken. It is saved after every change, so a crash or a restart loses nothing.

Until its results are saved, it is protected: it has its own copy of the scenarios, and nothing may touch its clusters.
"""

import json
import math
import random
import shutil
import threading
import time
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import contextmanager
from dataclasses import asdict, replace
from datetime import datetime
from fractions import Fraction
from pathlib import Path

from . import Problem, progress, reports, store
from .exams import Exam, load_exam
from .grade import Grade, Result, grade
from .hosts import Host, ensure_all, rebuild, room_for_own, wake
from .pick import Task, pick
from .reset import Stuck, footprints, reset_host, reset_scenario
from .scenarios import counting_for, read_scenario
from .score import Score, score
from .start import start
from .steps import follow, note, step

STATE = "exam/state.json"
KEPT = ("run", "state", "limit", "used", "current", "clusters")
KEPT_OF_TASK = ("seconds", "resets", "untouched", "attempted")


class Session:
    """state: new, running, grading (the time is over, the results are not saved yet) or done."""

    def __init__(self, exam: Exam, tasks: list[Task], seed: int, clock: Callable[[], float] = time.monotonic):
        self.exam, self.tasks, self.seed, self.clock = exam, tasks, seed, clock
        self.run = f"{exam.key}-{datetime.now():%Y%m%d-%H%M%S}"
        self.state = "new"
        self.limit = exam.minutes * 60 * len(tasks) // exam.tasks
        self.used = 0.0  # seconds. Only counts while the engine runs, so a restart costs no time
        self.since = clock()
        self.current = 1
        self.flags: set[int] = set()
        self.clusters: dict[str, str] = {}  # host: which cluster it was at the start
        self.hosts: dict[str, Host] = {}
        self.lost: set[str] = set()  # hosts whose cluster is gone or was replaced
        self.paused = False
        self.saving = threading.RLock()
        self.working = threading.Lock()  # one reset at a time, and no grading during it

    @classmethod
    def new(cls, key: str, seed: int | None = None, clock: Callable[[], float] = time.monotonic) -> "Session":
        """Picks the tasks and copies them. With a seed, it does not matter what was tried before."""
        protect()
        exam = load_exam(key)
        scenarios = counting_for(exam)
        if not scenarios:
            raise Problem(f"The exam '{key}' has no scenarios yet.")
        tried = {name: found[-1]["time"] for name, found in progress.attempts().items()} if seed is None else {}
        seed = random.randrange(1_000_000) if seed is None else seed
        room, wanted = room_for_own(exam), len(exam.own_hosts)
        if room < wanted:
            note(f"This machine has memory for {room} of {wanted} clusters that a task may break, so there are fewer such tasks.")
        small = replace(exam, own_hosts=exam.own_hosts[:room])
        tasks = pick(small, scenarios, tried, seed, min(exam.tasks, len(scenarios)))

        folder = store.STORE / "exam"
        if folder.exists():
            shutil.rmtree(folder)
        (folder / "exams" / key).mkdir(parents=True)
        shutil.copy(exam.path / "exam.yaml", folder / "exams" / key)
        for task in tasks:
            shutil.copytree(task.scenario.path, folder / "exams" / key / task.scenario.domain / task.scenario.name)
        for path in folder.rglob("*"):
            store.give_back(path)
        exam = load_exam(key, folder / "exams")
        for task in tasks:
            task.scenario = read_scenario(exam.path / task.scenario.domain / task.scenario.name, exam)
        return cls(exam, tasks, seed, clock)

    @follow()
    def start(self) -> None:
        """Brings every task to its start, and only then starts the clock."""
        self.hosts = ensure_all(self.exam, sorted({task.host for task in self.tasks}))
        waiting = len(self.tasks)
        step("tasks", f"0 of {waiting} are ready")
        with ThreadPoolExecutor(8) as pool:
            list(pool.map(lambda host: reset_host(self.exam, host), self.hosts.values()))
            started = [pool.submit(start, self.hosts[task.host], task.scenario) for task in self.tasks]
            try:
                for ready, task in enumerate(as_completed(started), 1):
                    task.result()
                    step("tasks", f"{ready} of {waiting} are ready")  # no names, because the learner reads this
            except BaseException:  # also Ctrl+C. Without this, all the others would still be started
                pool.shutdown(wait=False, cancel_futures=True)
                raise
        step("tasks", "Checking that none of them gives points yet")
        self.check_start(self.tasks)
        step("tasks", "Ready", ready=True)
        self.clusters = {name: host.identity() or "" for name, host in self.hosts.items()}
        self.state, self.since = "running", self.clock()
        self.save()

    def check_start(self, tasks: list[Task]) -> None:
        """Every task must begin without points. Remembers how it looks then."""
        with ThreadPoolExecutor(8) as pool:
            grades = list(pool.map(lambda task: grade(self.hosts[task.host], task.scenario, 0), tasks))
        for task, found in zip(tasks, grades):
            if found.problem or found.points:
                reason = found.problem or "it already gives points before any work"
                raise Problem(f"The setup of {task.scenario.name} is broken: {reason}", task.scenario.path)
        for name in {task.host for task in tasks}:  # after the checks, because a check may create something itself
            prints = footprints(self.hosts[name], [task.scenario for task in tasks if task.host == name])
            for task in tasks:
                task.untouched = prints.get(task.scenario.name, task.untouched)

    @follow()
    def connect(self) -> None:
        """Finds the clusters again after a restart. A cluster that was replaced has none of the work on it."""
        self.hosts, self.lost = {}, set()
        with ThreadPoolExecutor() as pool:
            found = list(pool.map(lambda name: wake(name, broken=name in self.exam.own_hosts), self.clusters))
        for host, (name, cluster) in zip(found, self.clusters.items()):
            if host and host.identity() in (cluster, None):  # one that does not answer now may do so later
                self.hosts[name] = host
            else:
                self.lost.add(name)
        self.since = self.clock()  # the learner could not work until now

    # --- the clock ---

    def tick(self) -> None:
        """Must be called every few seconds. A crash loses only the time since the last call."""
        with self.saving:
            now = self.clock()
            if self.running:
                passed = min(now - self.since, self.limit - self.used)
                self.used += passed
                self.tasks[self.current - 1].seconds += passed
                if self.used >= self.limit:
                    self.state = "grading"
            self.since = now
            self.save()

    @property
    def running(self) -> bool:
        return self.state == "running" and not self.paused

    def seconds_left(self) -> int:
        since = self.clock() - self.since if self.running else 0
        return max(0, math.ceil(self.limit - self.used - since))

    # --- what the learner does ---

    def open(self, number: int) -> None:
        self.tick()
        self.current = number
        self.save()

    def flag(self, number: int) -> None:
        self.flags ^= {number}
        self.save()

    def end(self) -> None:
        self.tick()
        self.state = "grading"
        self.save()

    def reset(self, number: int) -> list[str]:
        """Starts one task again. Returns new objects on its host that belong to no task."""
        task = self.tasks[number - 1]
        if task.scenario.own_cluster:
            self.rebuild(task.host)
            return []
        with self.working:
            self.must_run()
            if task.host not in self.hosts:
                raise Stuck(f"The cluster {task.host} is gone, and the work on it too.")
            others = [t.scenario.namespace for t in self.tasks if t.host == task.host and t is not task]
            with nameless([task]):
                strays = reset_scenario(self.hosts[task.host], task.scenario, others)
                self.check_start([task])
            task.resets += 1
            self.save()
            return strays

    def rebuild(self, name: str) -> None:
        """Builds a host again, with all its tasks. That takes minutes, so the clock stops.

        An own cluster is only put back, which takes about half a minute, and then its task starts again."""
        with self.working:
            self.tick()
            self.must_run()
            self.paused = True
            self.hosts.pop(name, None)
            self.lost.add(name)  # until the new one is ready
            try:
                host = Host(name)
                if name in self.exam.own_hosts:
                    reset_host(self.exam, host)
                else:
                    host = rebuild(self.exam, host)
                self.hosts[name] = host
                tasks = [task for task in self.tasks if task.host == name]
                with nameless(tasks):
                    with ThreadPoolExecutor(8) as pool:
                        list(pool.map(lambda task: start(host, task.scenario), tasks))
                    self.check_start(tasks)
                for task in tasks:
                    task.resets += 1
                self.clusters[name] = host.identity() or ""
                self.lost.discard(name)
            finally:
                self.since = self.clock()
                self.paused = False
            self.save()

    def must_run(self) -> None:
        """Asked while `working` is held: the time may have ended while a reset waited for another one."""
        if self.state != "running":
            raise Problem("The exam is over, so its tasks cannot be started again.")

    # --- after the end ---

    def grade(self) -> None:
        """Grades what has no grade yet, and saves each grade at once. So a crash loses nothing, and it can be repeated."""
        with self.working:
            waiting = [task for task in self.tasks if not task.grade or task.grade.problem]
            for name, host in self.hosts.items():
                fresh = [task for task in waiting if task.host == name and task.attempted is None]
                try:
                    prints = footprints(host, [task.scenario for task in fresh]) if fresh else {}
                except Problem:
                    continue  # it does not answer, and its tasks get no grade below
                for task in fresh:
                    task.attempted = prints[task.scenario.name] != task.untouched
            with ThreadPoolExecutor(8) as pool:
                list(pool.map(self.grade_one, waiting))
            if all(not task.grade.problem or task.host in self.lost for task in self.tasks):
                self.keep()

    def grade_one(self, task: Task) -> None:
        if task.host in self.hosts:
            try:
                found = grade(self.hosts[task.host], task.scenario, 10)
            except Exception as error:  # a full disk, for example. It must not cost the other tasks their grades
                found = Grade([], task.scenario.points, f"kubedryrun had a problem: {error}")
        else:
            found = Grade([], task.scenario.points, f"the cluster {task.host} was replaced, so the work on it is gone")
        with self.saving:
            task.grade = found
            self.save()

    def score(self) -> Score:
        def part(task: Task) -> Fraction | None:
            graded = task.grade and not task.grade.problem
            return Fraction(task.grade.points, task.grade.total) if graded else None

        return score(self.exam, [(task.scenario.domain, part(task)) for task in self.tasks])

    def keep(self) -> None:
        """Adds the results to the learner's progress. Only then the exam is not protected any more."""
        if self.state == "done":
            return
        reports.keep(self)
        graded = [task for task in self.tasks if task.grade and not task.grade.problem]
        for task in graded:
            progress.save(
                task.scenario,
                task.grade,
                run=self.run,
                mode="exam",
                seconds=round(task.seconds),
                attempted=task.grade.points > 0 if task.attempted is None else task.attempted,
                resets=task.resets,
            )
        progress.save_exam(self.run, self.score(), len(self.tasks) - len(graded))
        self.state = "done"
        self.save()

    # --- saving ---

    def save(self) -> None:
        with self.saving:
            tasks = [
                {"host": task.host, "scenario": f"{task.scenario.domain}/{task.scenario.name}"}
                | {name: getattr(task, name) for name in KEPT_OF_TASK}
                | {"grade": asdict(task.grade) if task.grade else None}
                for task in self.tasks
            ]
            text = {"v": 1, "exam": self.exam.key, "seed": self.seed, "flags": sorted(self.flags), "tasks": tasks}
            store.save(STATE, json.dumps(text | {name: getattr(self, name) for name in KEPT}, indent=1))


def load(clock: Callable[[], float] = time.monotonic) -> Session | None:
    """The last exam, if there is one."""
    path: Path = store.STORE / STATE
    if not path.is_file():
        return None
    try:
        saved = json.loads(path.read_text())
        exam = load_exam(saved["exam"], store.STORE / "exam/exams")
        tasks = []
        for number, task in enumerate(saved["tasks"], 1):
            found = task["grade"]
            if found:
                found = Grade([Result(**result) for result in found["results"]], found["total"], found["problem"])
            scenario = read_scenario(exam.path / task["scenario"], exam)
            tasks.append(Task(number, task["host"], scenario, grade=found, **{name: task[name] for name in KEPT_OF_TASK}))
        session = Session(exam, tasks, saved["seed"], clock)
        for name in KEPT:
            setattr(session, name, saved[name])
        session.flags = set(saved["flags"])
    except (ValueError, KeyError, TypeError, Problem) as error:
        raise Problem(
            f"The last exam cannot be read ({error}). To give it up: ./dryrun exam --discard", path
        ) from None
    return session


@contextmanager
def nameless(tasks: list[Task]) -> Iterator[None]:
    """A problem during an exam must not name a question, because the name is often half of the answer."""
    try:
        yield
    except Stuck:
        raise
    except Problem as problem:
        text = problem.text
        for task in tasks:
            text = text.replace(task.scenario.name, f"task {task.number}")
        raise Problem(text) from None


def unfinished() -> bool:
    """Whether there is an unfinished exam. One that cannot be read counts too, because nobody knows what is in it."""
    try:
        session = load()
    except Problem:
        return True
    return bool(session) and session.state != "done"


def discard() -> bool:
    """Throws an unfinished exam away. Returns whether there was one."""
    found = unfinished()
    if found:
        shutil.rmtree(store.STORE / "exam")
    return found


def clear() -> None:
    """Forgets all results and all finished exams. An unfinished one stays as it is."""
    if not unfinished():
        shutil.rmtree(store.STORE / "exam", ignore_errors=True)
    shutil.rmtree(store.STORE / reports.FOLDER, ignore_errors=True)
    (store.STORE / progress.FILE).unlink(missing_ok=True)


def protect() -> None:
    """Stops a command that would wipe an unfinished exam."""
    session = load()
    if session and session.state != "done":
        raise Problem(
            "An exam is not finished yet, and this would wipe it. "
            "Go on with ./dryrun exam, or throw it away with ./dryrun exam --discard"
        )
