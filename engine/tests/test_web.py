import asyncio
import http.server
import io
import json
import os
import re
import signal
import threading
import time
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from kubedryrun import Problem, progress, reports, session as session_module, steps, store, web
from kubedryrun.grade import Grade, Result
from kubedryrun.reset import Stuck
from kubedryrun.scenarios import find
from kubedryrun.session import Session

from fakes import FakeHost

TERMINAL = "http://localhost:4711/secret/"  # as the engine sees it. The browser must never hear of it

OWN = {"origin": "http://localhost:8000"}


@pytest.fixture
def page(world, clock, exams, change):
    change("demo/kettle/boil-water/question.md", "`", "<script>alert(1)</script> `")
    change("demo/kettle/pour-water/question.md", "`", "<script>alert(1)</script> `")
    exam = Session.new("demo", seed=7, clock=clock)
    exam.start()
    return web.Page(exam, TERMINAL, key="the-key")


@pytest.fixture
def client(page):
    """A browser that has opened the printed address."""
    client = TestClient(web.create_app(page), base_url="http://localhost:8000")
    assert client.get("/?key=the-key").status_code == 200
    return client


def test_the_printed_address_opens_the_exam(page):
    client = TestClient(web.create_app(page), base_url="http://localhost:8000")
    answer = client.get("/?key=the-key")
    assert answer.status_code == 200 and str(answer.url) == "http://localhost:8000/"  # the key does not stay visible
    assert "Task" in answer.text and 'src="/terminal/"' in answer.text and "secret" not in answer.text


@pytest.mark.parametrize("path", ["/", "/state", "/?key=wrong", "/static/page.js"])
def test_without_the_key_there_is_nothing(page, path):
    answer = TestClient(web.create_app(page), base_url="http://localhost:8000").get(path)
    assert answer.status_code == 403 and "Certified" not in answer.text and "secret" not in answer.text


def test_without_the_key_nothing_can_be_done(page):
    assert TestClient(web.create_app(page), base_url="http://localhost:8000").post("/end").status_code == 403
    assert page.session.state == "running"


@pytest.mark.parametrize("host", ["evil.example", "evil.example:8000", "192.168.1.5:8000", "localhost.evil.example"])
def test_another_name_for_this_machine_is_refused(client, host):
    assert client.get("/state", headers={"host": host}).status_code == 403


def test_another_website_cannot_press_a_button(client, page):
    assert client.post("/end", headers={"origin": "http://evil.example"}).status_code == 403
    assert client.post("/end", headers={"origin": "http://localhost:9999"}).status_code == 403
    assert page.session.state == "running"
    assert client.post("/end", headers={"origin": "http://localhost:8000"}).status_code == 200


def test_other_websites_cannot_show_the_page_in_a_frame(client):
    policy = client.get("/").headers["content-security-policy"]
    assert "frame-ancestors 'none'" in policy and "default-src 'self'" in policy
    assert "unsafe" not in policy


@pytest.fixture
def shell(monkeypatch):
    """A terminal that repeats what it gets, in place of ttyd."""

    class Shell:
        headers = []

        async def __aenter__(self):
            self.said = asyncio.Queue()
            return self

        async def __aexit__(self, *error):
            pass

        async def send(self, data):
            await self.said.put(data)

        async def __aiter__(self):
            while (said := await self.said.get()) != b"0exit":
                yield said

    def connect(address, **options):
        assert options["proxy"] is None
        asked.append(address)
        return Shell()

    asked = []
    monkeypatch.setattr(web, "connect", connect)
    return asked


def test_the_terminal_goes_through_the_page(client, shell):
    with client.websocket_connect("ws://localhost:8000/terminal/ws", ["tty"], headers=OWN) as terminal:
        terminal.send_text('{"AuthToken": ""}')
        assert terminal.receive_text() == '{"AuthToken": ""}'
        terminal.send_bytes(b"0ls")
        assert terminal.receive_bytes() == b"0ls"
        assert terminal.accepted_subprotocol == "tty"
    assert shell == ["ws://localhost:4711/secret/ws"]


def test_when_the_shell_ends_the_browser_hears_of_it(client, shell):
    with client.websocket_connect("ws://localhost:8000/terminal/ws", ["tty"], headers=OWN) as terminal:
        terminal.send_bytes(b"0exit")
        with pytest.raises(WebSocketDisconnect) as end:
            terminal.receive_bytes()
    assert end.value.code == 1000  # with any other code, ttyd's page connects again without asking


@pytest.mark.parametrize(
    "headers",
    [
        {"origin": "http://evil.example"},
        {"origin": "http://localhost:9999"},
        {},
        {"origin": "http://evil.example", "host": "evil.example"},
        {"origin": "http://localhost:8000", "cookie": "kubedryrun=wrong"},
    ],
)
def test_nobody_else_gets_the_terminal(page, client, shell, headers):
    if "cookie" in headers:
        client = TestClient(web.create_app(page), base_url="http://localhost:8000")
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("ws://localhost:8000/terminal/ws", ["tty"], headers=headers):
            pass
    assert shell == []


def test_only_the_page_itself_can_show_the_terminal(client, monkeypatch):
    asked = []
    monkeypatch.setattr(web, "urlopen", lambda address: asked.append(address) or io.BytesIO(b"<html>xterm</html>"))
    answer = client.get("/terminal/")
    assert answer.text == "<html>xterm</html>" and asked == [TERMINAL]
    assert "frame-ancestors 'self'" in answer.headers["content-security-policy"]


def test_the_terminal_is_never_behind_a_proxy(way_out):
    way_out(HTTP_PROXY="http://localhost:9", http_proxy="http://localhost:9")
    with http.server.HTTPServer(("localhost", 0), http.server.SimpleHTTPRequestHandler) as server:
        threading.Thread(target=server.handle_request).start()
        with web.urlopen(f"http://localhost:{server.server_port}/") as answer:
            assert answer.status == 200


def test_strange_letters_in_the_key_are_just_wrong(page):
    client = TestClient(web.create_app(page), base_url="http://localhost:8000")
    assert client.get("/?key=schl%C3%BCssel").status_code == 403


def test_before_the_end_nothing_is_given_away(client, page):
    sent = client.get("/").text + client.get("/state").text
    for task in page.session.tasks:
        assert task.scenario.name not in sent and task.scenario.title not in sent
        assert task.scenario.solutions[0].read_text().strip() not in sent
        for check in task.scenario.checks:
            assert check.title not in sent
        assert task.scenario.question.split()[0] in sent
    for path in ("/solution", "/check"):
        assert client.post(path).status_code in (404, 409)


def test_html_in_a_question_is_shown_as_text(client):
    text = client.get("/").text
    data = json.loads(re.search(r'<script type="application/json" id="data">(.*?)</script>', text, re.S)[1])
    shown = "".join(task["question"] for task in data["tasks"])
    assert "<script>" not in text.replace('<script type="application/json"', "").replace("<script src=", "")
    assert "&lt;script&gt;alert(1)" in shown and "<code>" in shown


def test_the_state_follows_what_the_learner_does(client, page, clock):
    client.post("/flag/2")
    client.post("/open/2")
    clock.now += 60
    state = client.get("/state").json()
    assert (state["state"], state["flags"], state["current"], state["left"]) == ("running", [2], 2, 29 * 60)
    assert client.post("/open/3").status_code == 404 and client.post("/flag/0").status_code == 404


def test_a_reset_says_what_it_left_alone(client, page, monkeypatch):
    monkeypatch.setattr(session_module, "reset_scenario", lambda *a: ["Pod stray in default"])
    answer = client.post("/reset/1")
    assert answer.status_code == 200 and answer.json()["strays"] == ["Pod stray in default"]


def test_the_page_knows_which_reset_stops_the_clock(client, page):
    page.session.tasks[0].scenario = replace(page.session.tasks[0].scenario, own_cluster=True)
    text = client.get("/").text
    assert text.count('"own": true') == 1 and text.count('"own": false') == 1


def test_a_cluster_that_is_just_put_back_is_not_called_lost(client, page):
    page.session.lost = {"tea01"}
    assert "the work on it is gone" in client.get("/").text
    page.session.paused = True
    assert "the work on it is gone" not in client.get("/").text


def test_the_terminal_can_still_log_in_after_a_reset_that_made_a_new_cluster(client, page, monkeypatch):
    task = page.session.tasks[0]
    task.scenario, known = replace(task.scenario, own_cluster=True), []
    monkeypatch.setattr(session_module.Session, "rebuild", lambda self, name: None)
    monkeypatch.setattr(web, "let_in", lambda host: known.append(host.name))
    assert client.post(f"/reset/{task.number}").status_code == 200
    assert known == [task.host]


def test_a_reset_that_gets_stuck_offers_a_new_cluster(client, page, monkeypatch):
    def stuck(*args):
        raise Stuck("Pod x cannot be removed from tea01.")

    monkeypatch.setattr(session_module, "reset_scenario", stuck)
    answer = client.post("/reset/1").json()
    assert answer["problem"].startswith("Pod x cannot be removed") and answer["rebuild"] == page.session.tasks[0].host


def test_a_problem_is_shown_and_not_a_traceback(client, monkeypatch):
    monkeypatch.setattr(session_module, "reset_scenario", lambda *a: (_ for _ in ()).throw(Problem("no answer")))
    answer = client.post("/reset/1")
    assert answer.status_code == 409 and answer.json()["problem"] == "no answer"


def finish(client, page, monkeypatch):
    def grade(host, scenario, wait):
        return Grade([Result(True, 2, "The <b>water</b>", ""), Result(False, 2, "The cup", "expected <hot>, found cold")], 4)

    monkeypatch.setattr(session_module, "grade", grade)
    client.post("/end")
    page.work()  # what the thread does every second
    return client.get("/").text


def test_the_report_explains_every_lost_point(client, page, monkeypatch):
    text = finish(client, page, monkeypatch)
    assert page.session.state == "done"
    assert "50%" in text and "Passed" in text
    assert "The &lt;b&gt;water&lt;/b&gt;" in text and "expected &lt;hot&gt;, found cold" in text
    for task in page.session.tasks:
        assert task.scenario.title in text and task.scenario.docs[0] in text
        assert task.scenario.solutions[0].read_text().strip().split("\n")[0][:20] in text


def test_the_report_says_where_the_idea_of_a_question_comes_from(client, page, monkeypatch):
    task = page.session.tasks[0]
    task.scenario = replace(task.scenario, based_on=["https://example.com/tea-tasks", "Ann Otter"])  # lint refuses the second one
    text = finish(client, page, monkeypatch)
    assert text.count("The idea comes from") == 1
    assert '<a href="https://example.com/tea-tasks"' in text and ">example.com/tea-tasks</a>" in text and "Ann Otter" in text


def test_the_report_opens_what_the_learner_worked_on(client, page, monkeypatch):
    monkeypatch.setattr(
        session_module, "footprints", lambda host, found: {s.name: "changed" if host.name == "tea01" else "as it was" for s in found}
    )
    monkeypatch.setattr(session_module, "grade", lambda *a: Grade([Result(False, 4, "all", "why")], 4))
    client.post("/end")
    page.work()
    tasks = re.findall(r"<details (.*?)>\s*<summary>\s*<span class=\"number\">(\d)", client.get("/").text)
    assert tasks == [("open", "1"), ("", "2")]


def test_after_the_time_the_page_grades_by_itself(client, page, clock, monkeypatch):
    clock.now += 31 * 60
    page.work()
    assert page.session.state == "done"
    assert client.get("/state").json()["state"] == "done"


def test_a_silent_host_leaves_the_choice_to_the_learner(client, page, monkeypatch):
    asked = []
    silent = page.session.tasks[1].scenario.name

    def grade(host, scenario, wait):
        asked.append(scenario.name)
        problem = "tea02 does not answer" if scenario.name == silent else ""
        return Grade([] if problem else [Result(True, 4, "all", "")], 4, problem)

    monkeypatch.setattr(session_module, "grade", grade)
    client.post("/end")
    page.work()
    page.work()
    assert asked.count(silent) == 1  # it does not try for ever by itself
    text = client.get("/").text
    assert "tea02 does not answer" in text and " to " in text and "Grade again" in text
    client.post("/grade")
    page.work()
    assert asked.count(silent) == 2
    assert client.post("/keep").status_code == 200 and page.session.state == "done"


def test_the_report_waits_until_the_results_are_saved(client, page, monkeypatch):
    keep, seen = reports.keep, []

    def look_first(session):
        seen.append((client.get("/").text, client.get("/state").json()))
        keep(session)

    monkeypatch.setattr(reports, "keep", look_first)
    client.post("/end")
    page.work()
    [(text, state)] = seen
    assert "Grading your exam" in text and "Grade again" not in text
    assert state["graded"] == 2 and not state["report"]
    assert client.get("/state").json()["report"] and "Grading your exam" not in client.get("/").text


def test_while_it_grades_again_the_old_report_is_not_shown(client, page, monkeypatch):
    answers, seen = False, []

    def grade(host, scenario, wait):
        seen.append((client.get("/").text, client.get("/state").json()))
        return Grade([Result(True, 4, "all", "")], 4) if answers else Grade([], 4, "it does not answer")

    monkeypatch.setattr(session_module, "grade", grade)
    client.post("/end")
    page.work()
    assert "Grade again" in client.get("/").text and client.get("/state").json()["report"]
    seen.clear()
    answers = True
    client.post("/grade")
    page.work()
    assert len(seen) == 2
    for text, state in seen:
        assert "Grading your exam" in text and "Grade again" not in text and not state["report"]
    assert seen[0][1]["graded"] == 0  # the old answers are no grades
    assert page.session.state == "done" and "Passed with 100%" in client.get("/").text


# --- practice ---


class FakePractice:
    def __init__(self, scenario):
        self.scenario, self.host, self.helped = scenario, FakeHost("tea01"), False

    def again(self):
        pass

    def check(self):
        return Grade([Result(False, 4, "all", "too cold")], 4), True

    def solution(self):
        self.helped = True
        return "kubectl boil water"


def test_a_task_of_the_report_can_be_practised(client, page, monkeypatch):
    monkeypatch.setattr(web, "Practice", FakePractice)
    monkeypatch.setattr(web, "let_in", lambda host: None)
    name = page.session.tasks[0].scenario.name
    assert client.post(f"/practise/{name}").status_code == 409  # not during an exam
    finish(client, page, monkeypatch)
    assert client.post(f"/practise/{name}").status_code == 200
    page.thread.join()
    text = client.get("/").text
    assert "Show solution" in text and '"host": "tea01"' in text and "kubectl boil water" not in text
    result = client.post("/check").json()
    assert result["points"] == 0 and result["checks"][0]["reason"] == "too cold"
    assert client.post("/solution").json()["solution"] == "kubectl boil water"
    client.post("/leave")
    assert "Passed" in client.get("/").text or "Failed" in client.get("/").text


def test_the_terminal_can_log_in_whenever_practice_starts_again(client, page, monkeypatch):
    known = []
    monkeypatch.setattr(web, "Practice", FakePractice)
    monkeypatch.setattr(web, "let_in", lambda host: known.append(host.name))
    finish(client, page, monkeypatch)
    client.post(f"/practise/{page.session.tasks[0].scenario.name}")
    page.thread.join()
    assert client.post("/again").status_code == 200
    assert known == ["tea01", "tea01"]  # the second time, it may be a new cluster


def test_practice_after_an_exam_stays_on_its_hosts(client, page, monkeypatch):
    asked = []
    monkeypatch.setattr(web, "Practice", FakePractice)
    monkeypatch.setattr(web, "let_in", lambda host: None)
    finish(client, page, monkeypatch)
    monkeypatch.setattr(web, "find", lambda name, folder=None, exam=None: asked.append((name, exam)) or page.session.tasks[0].scenario)
    assert client.post("/practise/boil-water").status_code == 200
    assert asked == [("boil-water", "demo")]


def test_the_page_can_practise_without_an_exam(monkeypatch, exams):
    monkeypatch.setattr(web, "Practice", FakePractice)
    page = web.Page(None, TERMINAL, key="k", practice=FakePractice(find("boil-water", exams)))
    client = TestClient(web.create_app(page), base_url="http://localhost:8000")
    assert "Show solution" in client.get("/?key=k").text
    page.work()


def test_the_thread_keeps_the_clock(page, clock):
    stop = web.keep_working(page, every=0.01)
    clock.now += 60
    end = time.monotonic() + 5
    while session_module.load().used < 60 and time.monotonic() < end:
        time.sleep(0.01)
    stop()
    assert session_module.load().used == 60


# --- the start page ---


@pytest.fixture
def start(world, monkeypatch):
    """The start page, in a browser that has opened the printed address."""
    monkeypatch.setattr(steps, "logged", False)
    monkeypatch.setattr(web, "Practice", FakePractice)
    monkeypatch.setattr(web, "open_terminal", lambda hosts: world.append(("terminal", *sorted(h.name for h in hosts))) or TERMINAL)
    monkeypatch.setattr(web, "close_terminal", lambda: world.append(("no terminal",)))
    return web.Page(None, "", key="the-key", home=True)


@pytest.fixture
def browser(start):
    client = TestClient(web.create_app(start), base_url="http://localhost:8000", headers=OWN)
    client.get("/?key=the-key")
    return client


def take_exam(browser, start):
    assert browser.post("/exam/demo").status_code == 200
    start.thread.join()
    browser.post("/end")
    start.work()
    return start.session.run


def leave_open(clock):
    """An exam that was closed in the middle, by another ./dryrun."""
    exam = Session.new("demo", seed=7, clock=clock)
    exam.start()
    clock.now += 60
    exam.tick()
    return exam


def test_the_start_page_offers_every_exam_and_says_how_much_is_solved(browser):
    save = {"run": "r", "mode": "practice", "seconds": 1}
    progress.save(find("boil-water"), Grade([Result(True, 4, "", "")], 4), **save)
    text = browser.get("/").text
    assert 'data-post="/exam/demo"' in text and "Certified Tea Maker" in text
    assert "1 of 3 questions" in text and "2 tasks in 30 minutes, 50% to pass" in text
    assert browser.get("/state").json() == {"state": "home"}


def test_an_exam_opens_by_itself_when_it_is_ready(browser, start, world, monkeypatch):
    go, begun = threading.Event(), threading.Event()
    monkeypatch.setattr(session_module, "reset_host", lambda exam, host: begun.set() or go.wait(5))
    assert browser.post("/exam/demo").status_code == 200
    begun.wait(5)
    state = browser.get("/state").json()
    assert state["state"] == "starting" and {"name": "tasks", "text": "0 of 2 are ready", "ready": False} in state["lines"]
    text = browser.get("/").text
    assert "Preparing your exam" in text and "0 of 2 are ready" in text
    for scenario in (find("boil-water"), find("pour-water"), find("serve-tea")):
        assert scenario.name not in text and scenario.title not in text
    assert browser.post("/exam/demo").status_code == 409  # one at a time
    go.set()
    start.thread.join()
    assert browser.get("/state").json()["state"] == "running" and 'src="/terminal/"' in browser.get("/").text
    assert world[-1] == ("terminal", "tea01", "tea02")


def test_the_terminal_takes_no_time_from_the_exam(browser, start, clock, monkeypatch):
    def slow(hosts):
        clock.now += 60
        return TERMINAL

    new = Session.new
    monkeypatch.setattr(Session, "new", lambda key: new(key, clock=clock))
    monkeypatch.setattr(web, "open_terminal", slow)
    browser.post("/exam/demo")
    start.thread.join()
    assert start.session.seconds_left() == 30 * 60


def test_a_start_that_fails_says_why_and_can_be_repeated(browser, start, monkeypatch):
    def full(exam, names):
        raise Problem("The disk is full. <b>See</b> what Docker uses.")

    works = session_module.ensure_all
    monkeypatch.setattr(session_module, "ensure_all", full)
    browser.post("/exam/demo")
    start.thread.join()
    text = browser.get("/").text
    assert "The disk is full. &lt;b&gt;See&lt;/b&gt; what Docker uses." in text and 'data-post="/exam/demo"' in text
    monkeypatch.setattr(session_module, "ensure_all", works)
    browser.post("/exam/demo")
    start.thread.join()
    assert browser.get("/state").json()["state"] == "running"


def test_a_surprise_during_a_start_does_not_lock_the_page(browser, start, monkeypatch, capsys):
    monkeypatch.setattr(session_module, "ensure_all", lambda *a: 1 / 0)
    browser.post("/exam/demo")
    start.thread.join()
    assert "kubedryrun has a problem" in browser.get("/").text and "ZeroDivisionError" in capsys.readouterr().err
    assert browser.get("/state").json()["state"] == "home"


def test_an_unfinished_exam_can_go_on(browser, start, clock):
    exam = leave_open(clock)
    text = browser.get("/").text
    assert "0:29:00 left" in text and 'data-post="/continue"' in text and 'data-post="/discard"' in text
    assert browser.post("/continue").status_code == 200
    start.thread.join()
    assert start.session.run == exam.run and browser.get("/state").json()["state"] == "running"


def test_an_unfinished_exam_is_protected_on_the_start_page(browser, start, clock):
    earlier = take_exam(browser, start)
    browser.post("/home")
    for name in ("boil-water", "pour-water", "serve-tea"):
        progress.save(find(name), Grade([Result(True, 1, "", ""), Result(False, 3, "", "")], 4), run="r", mode="practice", seconds=1)
    assert find("serve-tea").title in browser.get("/").text
    exam = leave_open(clock)
    text = browser.get("/").text
    for task in exam.tasks:  # an earlier exam may have had the same questions
        assert task.scenario.name not in text and task.scenario.title not in text
    assert 'data-post="/exam/' not in text and "25%" in text
    answer = browser.get(f"/reports/{earlier}", follow_redirects=False)
    assert answer.status_code == 303 and answer.headers["location"] == "/" and "Solution" not in answer.text
    assert browser.post("/exam/demo").status_code == browser.post("/practise/boil-water?exam=demo").status_code == 409
    assert session_module.load().run == exam.run and start.thread is not None and not start.waits_for


def test_a_cluster_that_is_gone_is_named_when_the_exam_goes_on(browser, start, clock, monkeypatch):
    leave_open(clock)
    monkeypatch.setattr(FakeHost, "identity", lambda self: "new" if self.name == "tea02" else f"id of {self.name}")
    browser.post("/continue")
    start.thread.join()
    assert "The cluster tea02 was removed or replaced" in browser.get("/").text


def test_an_unfinished_exam_can_be_thrown_away(browser, start, clock):
    leave_open(clock)
    assert browser.post("/discard").status_code == 200
    assert session_module.load() is None and 'data-post="/exam/demo"' in browser.get("/").text


def test_an_exam_that_cannot_be_read_can_be_thrown_away(browser, clock):
    leave_open(clock)
    (store.STORE / "exam/state.json").write_text("{")
    text = browser.get("/").text
    assert "cannot be read" in text and 'data-post="/continue"' not in text and 'data-post="/discard"' in text
    browser.post("/discard")
    assert 'data-post="/exam/demo"' in browser.get("/").text


def test_an_open_exam_cannot_be_thrown_away_or_left(browser, start):
    browser.post("/exam/demo")
    start.thread.join()
    for path in ("/discard", "/clear", "/home", "/continue", "/exam/demo", "/practise/boil-water"):
        assert browser.post(path).status_code == 409
    assert session_module.load().run == start.session.run and start.session.running


def test_from_the_report_there_is_a_way_back(browser, start, world):
    take_exam(browser, start)
    assert 'data-post="/home"' in browser.get("/").text
    assert browser.post("/home").status_code == 200
    assert browser.get("/state").json() == {"state": "home"} and world[-1] == ("no terminal",)


def test_an_old_report_shows_the_question_and_the_solution_of_its_time(browser, start, exams, change):
    change("demo/kettle/boil-water/question.md", "`", "<script>alert(1)</script> `")
    change("demo/kettle/pour-water/question.md", "`", "<script>alert(1)</script> `")
    run = take_exam(browser, start)
    titles = [task.scenario.title for task in start.session.tasks]
    browser.post("/home")
    assert f'href="/reports/{run}"' in browser.get("/").text
    for file in exams.glob("demo/*/*/question.md"):
        file.write_text("Something else")
    for file in exams.glob("demo/*/*/solution.sh"):
        file.write_text("something else")
    text = browser.get(f"/reports/{run}").text
    assert all(title in text for title in titles) and "omething else" not in text
    assert "&lt;script&gt;alert(1)" in text and "<script>" not in text
    assert text.count("has changed since") == 2 and 'href="/"' in text
    assert "Is a check of this task wrong?" not in text  # it may be right today


def test_a_question_that_is_gone_cannot_be_tried_again(browser, start, exams):
    run = take_exam(browser, start)
    browser.post("/home")
    text = browser.get(f"/reports/{run}").text
    assert text.count("Try again") == 2 and text.count("Is a check of this task wrong?") == 2
    for scenario in exams.glob("demo/*/*/meta.yaml"):
        scenario.unlink()
    text = browser.get(f"/reports/{run}").text
    assert "Try again" not in text and text.count("is not here any more") == 2


def test_exams_without_a_report_are_only_listed(browser, world):
    store.append("results.jsonl", '{"v": 1, "type": "exam", "run": "demo-20250101-080000", "score": 49.9, "pass_mark": 50, "not_graded": 0}')
    text = browser.get("/").text
    assert "1 Jan 2025" in text and "49%" in text and "Failed" in text and "/reports/" not in text


@pytest.mark.parametrize("run", ["nothing", "%2e%2e%2fresults", "..%2f..%2fexam%2fstate", "results", "*"])
def test_a_name_from_the_address_never_becomes_a_path(browser, start, run):
    take_exam(browser, start)
    browser.post("/home")
    answer = browser.get(f"/reports/{run}")
    assert answer.status_code == 404
    assert browser.post(f"/exam/{run}").status_code in (404, 405) and browser.post(f"/practise/{run}").status_code in (404, 405, 409)
    assert browser.post(f"/practise/boil-water?exam={run}").status_code == 404


def test_a_weak_skill_can_be_practised_on_the_hosts_of_its_exam(browser, start, world, cafe, monkeypatch):
    progress.save(find("boil-water"), Grade([Result(True, 1, "", ""), Result(False, 3, "", "")], 4), run="r", mode="practice", seconds=1)
    text = browser.get("/").text
    assert 'data-post="/practise/boil-water?exam=cafe"' in text and "Steam the milk" in text and "25%" in text
    asked = []
    monkeypatch.setattr(web, "find", lambda name, exam=None: asked.append(exam) or find(name))
    assert browser.post("/practise/boil-water?exam=cafe").status_code == 200
    start.thread.join()
    assert asked == ["cafe"] and world[-1] == ("terminal", "tea01")
    assert "Back to the start page" in browser.get("/").text
    browser.post("/leave")
    assert browser.get("/state").json() == {"state": "home"} and world[-1] == ("no terminal",)


def test_the_history_can_be_cleared(browser, start, clock):
    run = take_exam(browser, start)
    browser.post("/home")
    assert "1 exam" in browser.get("/").text
    exam = leave_open(clock)
    assert "Your unfinished exam stays" in browser.get("/").text
    assert browser.post("/clear").status_code == 200
    text = browser.get("/").text
    assert 'data-post="/clear"' not in text and reports.load(run) is None
    assert session_module.load().run == exam.run and 'data-post="/continue"' in text


POSTS = ["/exam/demo", "/continue", "/discard", "/clear", "/home", "/practise/boil-water", "/leave"]


@pytest.mark.parametrize("path", POSTS)
def test_nobody_else_can_press_a_button_of_the_start_page(browser, start, clock, path):
    exam = leave_open(clock)
    stranger = TestClient(web.create_app(start), base_url="http://localhost:8000", headers=OWN)
    assert stranger.post(path).status_code == 403
    assert browser.post(path, headers={"origin": "http://evil.example"}).status_code == 403
    assert browser.get(path).status_code in (404, 405)  # a link or a picture on another website can only do this
    assert session_module.load().run == exam.run and not start.thread


def test_nobody_else_can_read_an_old_report(browser, start):
    run = take_exam(browser, start)
    browser.post("/home")
    stranger = TestClient(web.create_app(start), base_url="http://localhost:8000")
    assert stranger.get(f"/reports/{run}").status_code == 403
    assert browser.get(f"/reports/{run}", headers={"host": "evil.example"}).status_code == 403


def test_no_page_has_a_script_or_a_style_inside(browser, start, clock):
    pages = [browser.get("/").text]
    run = take_exam(browser, start)
    pages.append(browser.get("/").text)
    browser.post("/home")
    pages += [browser.get("/").text, browser.get(f"/reports/{run}").text]
    leave_open(clock)
    pages.append(browser.get("/").text)
    start.waits_for = "your exam"
    pages.append(browser.get("/").text)
    for text in pages:
        assert not re.search(r"<script(?! src=)|<style|\sstyle=|\son\w+=", text)


def test_without_a_start_page_nothing_leads_to_it(client, page, monkeypatch):
    text = finish(client, page, monkeypatch)
    assert "start page" not in text
    for path in ("/home", "/exam/demo", "/continue", "/discard", "/clear"):
        assert client.post(path).status_code == 409
    assert client.get(f"/reports/{page.session.run}", follow_redirects=False).status_code == 303
    assert page.session.state == "done"


def test_there_is_no_terminal_before_an_exam(browser, shell):
    assert browser.get("/terminal/").status_code == browser.get("/terminal/token").status_code == 409
    with pytest.raises(WebSocketDisconnect):
        with browser.websocket_connect("ws://localhost:8000/terminal/ws", ["tty"], headers=OWN):
            pass
    assert shell == []


# --- the running page and other commands ---


@pytest.fixture
def served(page, monkeypatch, tmp_path):
    """during(action) opens the page, does the action, and presses Ctrl+C."""
    monkeypatch.setattr(web, "docker", lambda *a: "127.0.0.1:4712")
    monkeypatch.setattr(web, "close_terminal", lambda: None)
    monkeypatch.setattr(web, "KEY", tmp_path / "key")

    def during(action, page=page):
        found = []

        def other_command():
            try:
                for _ in range(100):
                    if page.server and page.server.started:
                        break
                    time.sleep(0.05)
                found.append(action())
            except Problem as problem:
                found.append(str(problem))
            finally:
                os.kill(os.getpid(), signal.SIGINT)

        thread = threading.Thread(target=other_command)
        thread.start()
        web.serve(page)
        thread.join()
        return found[0]

    return during


def test_another_command_can_use_the_running_page(served, page, monkeypatch, capsys):
    monkeypatch.setattr("kubedryrun.session.reset_scenario", lambda *a: ["Pod x in default"])
    modes = []
    found = served(lambda: modes.append(web.KEY.stat().st_mode & 0o077) or web.press("/reset/2"))
    assert found == {"strays": ["Pod x in default"]} and modes == [0]  # nobody else may read the key
    assert page.session.tasks[1].resets == 1
    shown = capsys.readouterr().err
    assert "http://localhost:4712/?key=the-key" in shown and "./dryrun exam" in shown
    assert not web.KEY.exists()


def test_a_problem_on_the_page_reaches_the_other_command(served, monkeypatch):
    def stuck(*a):
        raise Stuck("Pod x cannot be removed from tea01.")

    monkeypatch.setattr("kubedryrun.session.reset_scenario", stuck)
    found = served(lambda: web.press("/reset/1"))
    assert "Pod x cannot be removed from tea01." in found and "The page can build" in found


def test_the_clock_starts_when_the_page_opens(served, page, clock):
    clock.now += 180  # the image of the terminal had to be downloaded
    served(page.work)
    assert page.session.seconds_left() == 30 * 60


def test_ctrl_c_does_not_wait_for_what_is_being_prepared(served, start, monkeypatch, capsys):
    """A command that Docker runs seems to succeed when Ctrl+C stops it, so the rest would go on."""
    go, ended = threading.Event(), []
    monkeypatch.setattr(web.os, "_exit", ended.append)
    served(lambda: start.prepare("your exam", lambda: go.wait(5) and 1 / 0), start)
    assert ended == [0] and "Stopped." in capsys.readouterr().err
    go.set()
    start.thread.join()
    assert "Traceback" not in capsys.readouterr().err


def test_without_the_page_the_other_command_says_so(served):
    with pytest.raises(Problem, match="Go on with it first: ./dryrun exam"):
        web.press("/reset/1")


def test_the_clock_survives_a_surprise(page, monkeypatch, capsys):
    calls = []

    def work():
        calls.append(1)
        raise OSError("no space left on device")

    monkeypatch.setattr(page, "work", work)
    stop = web.keep_working(page, every=0.01)
    time.sleep(0.2)
    stop()
    assert len(calls) > 1 and "no space left on device" in capsys.readouterr().err
