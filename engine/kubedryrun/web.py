"""The pages in the browser. They only answer the one that was opened with the printed address."""

import asyncio
import json
import os
import secrets
import threading
import traceback
from collections.abc import Callable, Iterable
from contextlib import suppress
from datetime import datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, Request as Press, build_opener

import uvicorn
from fastapi import FastAPI, Query, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markdown_it import MarkdownIt
from starlette.requests import HTTPConnection
from websockets.asyncio.client import connect
from websockets.exceptions import ConnectionClosed

from . import Problem, progress, reports, say, session as sessions
from .exams import all_exams, load_exam
from .hosts import ENGINE, Host, docker
from .pick import Task
from .practice import Practice
from .progress import Standings, fingerprint
from .reports import shown
from .reset import Stuck
from .scenarios import Scenario, find
from .session import Session
from .steps import WHERE, Steps, follow, minutes
from .terminal import close_terminal, let_in, open_terminal

HERE = Path(__file__).parent
PORT = 8000  # inside the engine. Docker chooses the one on this machine
COOKIE = "kubedryrun"
KEY = Path("/tmp/kubedryrun-key")  # inside the engine, for other commands that run there
TEMPLATES = Environment(loader=FileSystemLoader(HERE / "templates"), autoescape=True, undefined=StrictUndefined)
MARKDOWN = MarkdownIt("commonmark", {"html": False})
urlopen = build_opener(ProxyHandler({})).open  # the terminal and the page are never behind the learner's proxy


class Page:
    """What the browser shows: an exam, its report, one question to practise, or the start page if there is one."""

    def __init__(self, session: Session | None, terminal: str, key: str = "", practice: Practice | None = None, home: bool = False):
        self.session, self.terminal, self.practice, self.home = session, terminal, practice, home
        self.key = key or secrets.token_urlsafe(32)
        self.wants_grade = True
        self.busy = threading.Lock()
        self.server: uvicorn.Server | None = None
        self.waits_for = ""  # what is being prepared, for example "your exam"
        self.steps = Steps()
        self.failed = ""  # why the last thing did not start
        self.thread: threading.Thread | None = None

    def work(self) -> None:
        """Called all the time in the background: runs the clock, and grades when it is over."""
        session = self.session
        if not session or session.state == "done":
            return
        session.tick()
        if session.state == "grading" and self.wants_grade:
            try:
                session.grade()
            finally:  # a cluster that does not answer is only asked again when the learner says so
                self.wants_grade = False

    # --- what takes a while ---

    def prepare(self, what: str, action: Callable[[], None]) -> None:
        """Does something slow in the background. Until it is done, the page shows its steps."""
        if not self.busy.acquire(blocking=False):
            raise Problem("Something else is still being prepared. Reload the page.")
        self.waits_for, self.failed, self.steps = what, "", Steps()

        def run() -> None:
            try:
                with follow() as self.steps:
                    action()
            except Problem as problem:
                self.failed = str(problem)
                if not self.closing:
                    say(self.failed)
            except Exception:  # whatever it is, the learner must be able to try again
                self.failed = "kubedryrun has a problem. ./dryrun shows it."
                if not self.closing:
                    traceback.print_exc()
            finally:
                self.waits_for = ""
                self.busy.release()

        self.thread = threading.Thread(target=run, daemon=True)
        self.thread.start()

    @property
    def closing(self) -> bool:
        """After Ctrl+C. That stops kind and everything else too, so their problems are no news."""
        return bool(self.server and self.server.should_exit)

    def begin(self, key: str) -> None:
        session = Session.new(key)
        session.start()
        self.enter(session)

    def go_on(self) -> None:
        session = sessions.load()
        session.connect()
        self.enter(session)

    def enter(self, session: Session) -> None:
        self.reach(session.hosts.values())
        session.since = session.clock()  # the learner could not work until now
        self.wants_grade = True
        self.session = session

    def practise(self, scenario: Scenario) -> None:
        practice = Practice(scenario)
        self.reach([practice.host])
        self.practice = practice

    def reach(self, hosts: Iterable[Host]) -> None:
        """Lets the terminal log in to these hosts. If there is one already, the shell in it stays."""
        if not self.terminal:
            self.terminal = open_terminal(list(hosts))
            return
        for host in hosts:
            let_in(host)

    @property
    def at_home(self) -> bool:
        return self.home and not (self.session or self.practice or self.waits_for)

    def go_home(self) -> None:
        self.session, self.practice, self.terminal, self.failed = None, None, "", ""
        close_terminal()

    # --- what the browser gets ---

    def html(self) -> str:
        if self.waits_for:
            return render("waiting.html", what=self.waits_for, steps=self.steps.data(), time=self.steps.time, where=WHERE)
        if self.practice:
            return self.practice_page()
        if not self.session:
            return self.home_page()
        if self.session.state == "running":
            return self.exam_page()
        if self.has_report:
            return self.report_page(reports.report(self.session), open=self.session.state != "done")
        return render("grading.html", exam=self.session.exam, count=len(self.session.tasks))

    @property
    def has_report(self) -> bool:
        """Not while it grades or saves the results, even if every task already has a grade."""
        session = self.session
        if session.state == "grading":
            return not self.wants_grade and all(task.grade for task in session.tasks)
        return session.state == "done"

    def exam_page(self) -> str:
        exam = self.session.exam
        # Only what a candidate may know: no names, no titles, no checks and no solutions
        tasks = [
            {"number": t.number, "host": t.host, "own": t.scenario.own_cluster, "question": question(t.scenario.question)}
            for t in self.session.tasks
        ]
        data = {"mode": "exam", "tasks": tasks, "state": self.state()}
        return self.work_page(exam.title, data, exam.docs, () if self.session.paused else sorted(self.session.lost))

    def practice_page(self) -> str:
        scenario = self.practice.scenario
        task = {"number": 1, "host": self.practice.host.name, "question": question(scenario.question)}
        back = "Back to the report" if self.session else "Back to the start page" if self.home else ""
        data = {"mode": "practice", "tasks": [task], "title": scenario.title, "minutes": scenario.minutes, "back": back}
        return self.work_page(scenario.title, data, scenario.docs)

    def work_page(self, title: str, data: dict, docs: list[str], lost: Iterable[str] = ()) -> str:
        links = [(urlsplit(link).netloc + urlsplit(link).path.rstrip("/"), link) for link in docs]
        return render("work.html", title=title, data=data, docs=links, lost=lost)

    def report_page(self, report: dict, open: bool = False, taken: datetime | None = None) -> str:
        """`open` if the result can still change. An earlier exam also says when it was."""
        return render(
            "report.html",
            report=report,
            open=open,
            taken=taken,
            home=self.home,
            failed=self.failed,
            today={task["number"]: today(task, report["exam"]) for task in report["tasks"]},
            minutes=minutes,
            question=question,
            percent=lambda part: f"{part * 100:.4g}%",
        )

    def home_page(self) -> str:
        """While an exam is unfinished, this names no question either: it may be one of that exam."""
        last, problem = None, ""
        try:
            last = sessions.load()
        except Problem as error:
            problem = str(error)
        unfinished = last if last and last.state != "done" else None
        titles = {key: load_exam(key).title for key in all_exams()}
        known = reports.known()
        return render(
            "home.html",
            failed=self.failed,
            problem=problem,
            unfinished=unfinished,
            locked=bool(unfinished or problem),
            exams=[about(standings) for standings in progress.standings()],
            taken=[(exam, titles.get(exam.exam, exam.exam), exam.run in known) for exam in progress.taken()],
            tried=len(progress.attempts()),
            hours=lambda seconds: f"{seconds // 3600}:{seconds // 60 % 60:02}:{seconds % 60:02}",
        )

    def state(self) -> dict:
        session = self.session
        if self.waits_for:
            return {"state": "starting", **self.steps.data()}
        if self.practice or not session:
            return {"state": "practice" if self.practice else "home"}
        return {
            "state": session.state,
            "left": session.seconds_left(),
            "limit": session.limit,
            "current": session.current,
            "flags": sorted(session.flags),
            "graded": sum(bool(task.grade and not task.grade.problem) for task in session.tasks),
            "report": self.has_report,
        }


def render(template: str, **values) -> str:
    return TEMPLATES.get_template(template).render(**values)


def question(text: str) -> str:
    return MARKDOWN.render(text)


def today(task: dict, exam: str) -> str:
    """Whether a question of an earlier exam is still there, and still the same."""
    try:
        return "same" if fingerprint(find(task["scenario"], exam=exam)) == task["hash"] else "changed"
    except Problem:
        return "gone"


def about(standings: Standings) -> dict:
    """What the start page shows about an exam."""
    exam, now = standings
    skills = {skill: text for domain in exam.domains.values() for skill, text in domain.skills.items()}
    domains = []
    for domain in exam.domains.values():
        count = sum(scenario.domain == domain.key for scenario, _ in now)
        domains.append({"title": domain.title, "weight": domain.weight, "solved": standings.count("solved", domain.key), "count": count})
    weakest = [(skills[weak.skill], weak.share, weak.scenarios) for weak in progress.weakest(now)]
    return {"exam": exam, "solved": standings.count("solved"), "count": len(now), "domains": domains, "weakest": weakest}


def create_app(page: Page) -> FastAPI:
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    policy = "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    # ttyd is one file with its scripts and styles inside
    terminal_policy = (
        "default-src 'self' data:; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
        "connect-src 'self' ws://localhost:* ws://127.0.0.1:*; "  # some browsers do not count ws: as 'self'
        "frame-ancestors 'self'; base-uri 'none'; form-action 'none'"
    )

    def is_key(text: str) -> bool:
        return secrets.compare_digest(text.encode(), page.key.encode())

    def local(request: HTTPConnection) -> bool:
        return urlsplit(f"//{request.headers.get('host', '')}").hostname in ("localhost", "127.0.0.1")

    def from_the_page(request: HTTPConnection) -> bool:
        return request.headers.get("origin") == f"http://{request.headers.get('host')}"

    @app.middleware("http")
    async def guard(request: Request, answer: Callable):
        """Other websites can send requests to this machine through the browser. None of them may get through."""
        if not local(request):
            return Response("Open the page as http://localhost", 403)
        if request.url.path == "/" and is_key(request.query_params.get("key", "")):
            response = RedirectResponse("/", 303)  # so the key does not stay in the address bar
            response.set_cookie(COOKIE, page.key, httponly=True, samesite="lax")
            return response
        if not is_key(request.cookies.get(COOKIE, "")):
            return Response("Open the address that ./dryrun has printed. It contains a key.", 403)
        # Browsers always say where a click comes from. Without an origin it is our own "reset" command
        if request.method != "GET" and "origin" in request.headers and not from_the_page(request):
            return Response("This request comes from another website.", 403)
        response = await answer(request)
        inside = request.url.path.startswith("/terminal/")
        response.headers["Content-Security-Policy"] = terminal_policy if inside else policy
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(Problem)
    def problem(request: Request, error: Problem):
        more = {"rebuild": request.state.host} if isinstance(error, Stuck) else {}
        return JSONResponse({"problem": str(error), **more}, 409)

    app.mount("/static", StaticFiles(directory=HERE / "static"))

    def exam(state: str) -> Session:
        if page.waits_for or page.practice or not page.session or page.session.state != state:
            raise Problem("This is not possible at the moment. Reload the page.")
        return page.session

    def only_at_home() -> None:
        if not page.at_home:
            raise Problem("This is only possible on the start page. Reload the page.")

    def task(number: int) -> Task | None:
        tasks = exam("running").tasks
        return tasks[number - 1] if 1 <= number <= len(tasks) else None

    def nothing(what: str = "task") -> JSONResponse:
        return JSONResponse({"problem": f"There is no such {what}."}, 404)

    @app.get("/", response_class=HTMLResponse)
    def show():
        return page.html()

    @app.get("/state")
    def state():
        return page.state()

    # --- the terminal ---

    # It goes through the page, so there is one port to open, one key, and one guard

    def ttyd(path: str = ""):
        if not page.terminal:
            raise Problem("There is no terminal at the moment.")
        return urlopen(page.terminal + path)

    @app.get("/terminal/", response_class=HTMLResponse)
    def terminal():
        with ttyd() as answer:
            return answer.read()

    @app.get("/terminal/token")
    def token():
        with ttyd("token") as answer:
            return Response(answer.read(), media_type="application/json")

    @app.websocket("/terminal/ws")
    async def shell(browser: WebSocket):
        # The guard above does not see this kind of request
        allowed = local(browser) and from_the_page(browser) and is_key(browser.cookies.get(COOKIE, ""))
        if not (allowed and page.terminal):
            return await browser.close(1008)
        async with connect("ws" + page.terminal.removeprefix("http") + "ws", subprotocols=["tty"], proxy=None) as ttyd:
            await browser.accept("tty")

            async def typed():
                with suppress(ConnectionClosed):
                    while (message := await browser.receive())["type"] != "websocket.disconnect":
                        await ttyd.send(message.get("bytes") or message.get("text") or b"")

            async def printed():
                with suppress(ConnectionClosed, WebSocketDisconnect):
                    async for data in ttyd:
                        await (browser.send_bytes(data) if isinstance(data, bytes) else browser.send_text(data))

            typing, printing = asyncio.create_task(typed()), asyncio.create_task(printed())
            _, waiting = await asyncio.wait([typing, printing], return_when=asyncio.FIRST_COMPLETED)
            for one in waiting:
                one.cancel()
            await asyncio.wait([typing, printing])
            if typing in waiting:  # the shell has ended, and the browser is still there. It then offers a new one
                await browser.close()

    # --- the start page ---

    @app.post("/exam/{key}")
    def begin(key: str):
        only_at_home()
        if key not in all_exams():
            return nothing("exam")
        sessions.protect()
        page.prepare("your exam", lambda: page.begin(key))
        return {}

    @app.post("/continue")
    def go_on():
        only_at_home()
        if not sessions.unfinished():
            raise Problem("There is no unfinished exam. Reload the page.")
        page.prepare("your exam", page.go_on)
        return {}

    @app.post("/discard")
    def discard():
        only_at_home()
        sessions.discard()
        return {}

    @app.post("/clear")
    def clear():
        only_at_home()
        sessions.clear()
        return {}

    @app.get("/reports/{run}", response_class=HTMLResponse)
    def report(run: str):
        if not page.at_home or sessions.unfinished():
            return RedirectResponse("/", 303)  # the exam that is open may have the same questions
        found = reports.load(run)
        taken = {exam.run: exam.time for exam in progress.taken()}
        return page.report_page(found, taken=taken.get(run)) if found else nothing("report")

    @app.post("/home")
    def home():
        if page.home and page.session:
            exam("done")
        else:
            only_at_home()
        page.go_home()
        return {}

    # --- during the exam ---

    @app.post("/open/{number}")
    def open_task(number: int):
        if not task(number):
            return nothing()
        page.session.open(number)
        return page.state()

    @app.post("/flag/{number}")
    def flag(number: int):
        if not task(number):
            return nothing()
        page.session.flag(number)
        return page.state()

    @app.post("/reset/{number}")
    def reset(number: int, request: Request):
        chosen = task(number)
        if not chosen:
            return nothing()
        request.state.host = chosen.host
        strays = page.session.reset(number)
        if chosen.scenario.own_cluster:
            let_in(page.session.hosts[chosen.host])  # it is a new cluster if the old one could not be put back
        return {"strays": strays}

    @app.post("/rebuild/{host}")
    def rebuild(host: str):
        if host not in {task.host for task in exam("running").tasks}:
            return nothing()
        page.session.rebuild(host)
        let_in(page.session.hosts[host])
        return page.state()

    @app.post("/end")
    def end():
        exam("running").end()
        return page.state()

    # --- after the exam ---

    @app.post("/grade")
    def grade_again():
        exam("grading").connect()
        page.wants_grade = True
        return page.state()

    @app.post("/keep")
    def keep():
        exam("grading").keep()
        return page.state()

    @app.post("/practise/{name}")
    def practise(name: str, key: str = Query("", alias="exam")):
        """After an exam it stays on its hosts. From the start page, the address says whose hosts to use."""
        if page.session:
            key = exam("done").exam.key
        else:
            only_at_home()
        if key not in all_exams():
            return nothing("exam")
        sessions.protect()
        scenario = find(name, exam=key)
        page.prepare("the question", lambda: page.practise(scenario))
        return {}

    # --- practice ---

    def practice() -> Practice:
        if not page.practice:
            raise Problem("This is only possible while you practise.")
        return page.practice

    @app.post("/check")
    def check():
        with page.busy:
            return shown(*practice().check())

    @app.post("/again")
    def again():
        with page.busy:
            practice().again()
            let_in(practice().host)  # it is a new cluster if the old one could not be cleaned
        return {}

    @app.post("/solution")
    def solution():
        return {"solution": practice().solution()}

    @app.post("/leave")
    def leave():
        if page.session:
            page.practice = None
        elif page.home and page.practice:
            page.go_home()
        return {}

    return app


def keep_working(page: Page, every: float = 1) -> Callable[[], None]:
    """Runs the clock and the grading in the background. Returns how to stop it."""
    stopped = threading.Event()

    def loop() -> None:
        while not stopped.wait(every):
            try:
                page.work()
            except Problem as problem:
                say(str(problem))
            except Exception:  # whatever it is, the clock must go on
                traceback.print_exc()

    thread = threading.Thread(target=loop, daemon=True)
    thread.start()

    def stop() -> None:
        stopped.set()
        thread.join(30)

    return stop


def serve(page: Page) -> None:
    """Shows the page until Ctrl+C."""
    port = docker("port", ENGINE, str(PORT)).splitlines()[0].rsplit(":", 1)[1]
    KEY.touch(0o600)
    KEY.write_text(page.key)
    page.server = uvicorn.Server(
        uvicorn.Config(create_app(page), host="0.0.0.0", port=PORT, log_level="warning", timeout_graceful_shutdown=3)
    )
    say(f"\nOpen this address in your browser:\n\n  http://localhost:{port}/?key={page.key}\n")
    if page.session and page.session.state == "running":
        say("Ctrl+C stops the clock and closes the page. Your work stays, and ./dryrun exam goes on with it.")
    elif page.home:
        say("Ctrl+C closes the page. An exam then stops its clock, and you can go on with it later.")
    else:
        say("Ctrl+C closes the page.")
    if page.session:
        page.session.since = page.session.clock()  # the learner could not work until now
    stop = keep_working(page)
    try:
        page.server.run()
    except KeyboardInterrupt:
        pass  # this is how the page is closed
    finally:
        stop()
        close_terminal()
        KEY.unlink()
        if page.thread and page.thread.is_alive():
            # A command that Docker runs seems to succeed when Ctrl+C stops it, so the thread would go on with the rest
            say("Stopped.")
            os._exit(0)


def press(path: str) -> dict:
    """Presses a button on the page that another ./dryrun shows. Both run in the same container."""
    try:
        request = Press(f"http://localhost:{PORT}{path}", method="POST", headers={"Cookie": f"{COOKIE}={KEY.read_text()}"})
        with urlopen(request) as answer:
            return json.load(answer)
    except HTTPError as error:
        found = json.load(error)
        more = f"\nThe page can build {found['rebuild']} again: press its reset button." if "rebuild" in found else ""
        raise Problem(found["problem"] + more) from None
    except (URLError, FileNotFoundError):
        raise Problem("Your exam is not open. Go on with it first: ./dryrun exam") from None
