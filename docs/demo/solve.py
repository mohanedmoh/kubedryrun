"""Solves the other tasks of the demo at the same time, so that its report is one of a whole exam.

One answer has a mistake, because the report should show the reason for a lost point. record.sh runs this in the engine.
"""

from concurrent.futures import ThreadPoolExecutor

from kubedryrun.hosts import Host
from kubedryrun.pick import Task
from kubedryrun.session import load

MISTAKES = {"blue-green-switch": "wrong-no-way-back.sh"}


def solve(task: Task) -> None:
    answer = task.scenario.path / MISTAKES.get(task.scenario.name, "solution.sh")
    Host(task.host).do(f"set -e\n{answer.read_text()}", user="candidate", timeout=300)


with ThreadPoolExecutor(4) as pool:
    list(pool.map(solve, load().tasks[1:]))
