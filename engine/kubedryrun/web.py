"""The exam page. It only answers the browser that was opened with the printed address."""

import asyncio
import json
import secrets
import threading
import traceback
from collections.abc import Callable
from contextlib import suppress
from fractions import Fraction
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, Request as Press, build_opener

import uvicorn
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markdown_it import MarkdownIt
from starlette.requests import HTTPConnection
from websockets.asyncio.client import connect
from websockets.exceptions import ConnectionClosed

from . import Problem, say
from .grade import Grade
from .hosts import ENGINE, docker
from .pick import Task
from .practice import Practice
from .reset import Stuck
from .scenarios import Scenario, find
from .session import Session
from .terminal import close_terminal, let_in, open_terminal

HERE = Path(__file__).parent
PORT = 8000  # inside the engine. Docker chooses the one on this machine
COOKIE = "kubedryrun"
KEY = Path("/tmp/kubedryrun-key")  # inside the engine, for other commands that run there
TEMPLATES = Environment(loader=FileSystemLoader(HERE / "templates"), autoescape=True, undefined=StrictUndefined)
MARKDOWN = MarkdownIt("commonmark", {"html": False})
urlopen = build_opener(ProxyHandler({})).open  # the terminal and the page are never behind the learner's proxy


class Page:
    """What the browser shows: an exam, its report, or one question to practise."""

    def __init__(self, session: Session | None, terminal: str, key: str = "", practice: Practice | None = None):
        self.session, self.terminal, self.practice = session, terminal, practice
        self.key = key or secrets.token_urlsafe(32)
        self.wants_grade = True
        self.busy = threading.Lock()
        self.server: uvicorn.Server | None = None

    def work(self) -> None:
        """Called all the time in the background: runs the clock, and grades when it is over."""
        if not self.session or self.session.state == "done":
            return
        self.session.tick()
        if self.session.state == "grading" and self.wants_grade:
            self.wants_grade = False  # a cluster that does not answer is only asked again when the learner says so
            self.session.grade()

    def html(self) -> str:
        if self.practice:
            return self.practice_page()
        if self.session.state == "running":
            return self.exam_page()
        graded = all(task.grade for task in self.session.tasks) and not self.wants_grade
        if self.session.state == "done" or graded:
            return self.report_page()
        return TEMPLATES.get_template("grading.html").render(exam=self.session.exam, count=len(self.session.tasks))

    def exam_page(self) -> str:
        exam = self.session.exam
        # Only what a candidate may know: no names, no titles, no checks and no solutions
        tasks = [
            {"number": t.number, "host": t.host, "own": t.scenario.own_cluster, "question": question(t.scenario)}
            for t in self.session.tasks
        ]
        data = {"mode": "exam", "tasks": tasks, "state": self.state()}
        return self.work_page(exam.title, data, exam.docs)

    def practice_page(self) -> str:
        scenario = self.practice.scenario
        task = {"number": 1, "host": self.practice.host.name, "question": question(scenario)}
        back = bool(self.session)
        data = {"mode": "practice", "tasks": [task], "title": scenario.title, "minutes": scenario.minutes, "back": back}
        return self.work_page(scenario.title, data, scenario.docs)

    def work_page(self, title: str, data: dict, docs: list[str]) -> str:
        links = [(urlsplit(link).netloc + urlsplit(link).path.rstrip("/"), link) for link in docs]
        return TEMPLATES.get_template("work.html").render(title=title, data=data, docs=links)

    def report_page(self) -> str:
        session = self.session
        return TEMPLATES.get_template("report.html").render(
            exam=session.exam,
            score=session.score(),
            tasks=session.tasks,
            open=session.state != "done",
            minutes=clock,
            solution=lambda task: task.scenario.solutions[0].read_text().strip(),
            question=lambda task: question(task.scenario),
            percent=lambda part: f"{float(part * 100):.4g}%",
            part=lambda grade: Fraction(grade.points, grade.total),
        )

    def state(self) -> dict:
        session = self.session
        if self.practice or not session:
            return {"state": "practice"}
        return {
            "state": session.state,
            "left": session.seconds_left(),
            "limit": session.limit,
            "current": session.current,
            "flags": sorted(session.flags),
            "graded": sum(task.grade is not None for task in session.tasks),
        }


def question(scenario: Scenario) -> str:
    return MARKDOWN.render(scenario.question)


def clock(seconds: float) -> str:
    minutes, rest = divmod(round(seconds), 60)
    return f"{minutes}:{rest:02}"


def shown(grade: Grade, attempted: bool) -> dict:
    checks = [{"title": r.title, "points": r.points, "passed": r.passed, "reason": r.reason} for r in grade.results]
    return {
        "points": grade.points,
        "total": grade.total,
        "full": grade.full,
        "problem": grade.problem,
        "attempted": attempted,
        "checks": checks,
    }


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
        if page.practice or not page.session or page.session.state != state:
            raise Problem("This is not possible at the moment. Reload the page.")
        return page.session

    def task(number: int) -> Task | None:
        tasks = exam("running").tasks
        return tasks[number - 1] if 1 <= number <= len(tasks) else None

    def nothing() -> JSONResponse:
        return JSONResponse({"problem": "There is no such task."}, 404)

    @app.get("/", response_class=HTMLResponse)
    def show():
        return page.html()

    @app.get("/state")
    def state():
        return page.state()

    # --- the terminal ---

    # It goes through the page, so there is one port to open, one key, and one guard

    @app.get("/terminal/", response_class=HTMLResponse)
    def terminal():
        with urlopen(page.terminal) as answer:
            return answer.read()

    @app.get("/terminal/token")
    def token():
        with urlopen(page.terminal + "token") as answer:
            return Response(answer.read(), media_type="application/json")

    @app.websocket("/terminal/ws")
    async def shell(browser: WebSocket):
        # The guard above does not see this kind of request
        if not (local(browser) and from_the_page(browser) and is_key(browser.cookies.get(COOKIE, ""))):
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
    def practise(name: str):
        exam("done")
        with page.busy:
            practice = Practice(find(name, exam=page.session.exam.key))
            let_in(practice.host)
            page.practice = practice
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
    else:
        say("Ctrl+C closes the page.")
    stop = keep_working(page)
    try:
        page.server.run()
    except KeyboardInterrupt:
        pass  # this is how the page is closed
    finally:
        stop()
        close_terminal()
        KEY.unlink()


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
