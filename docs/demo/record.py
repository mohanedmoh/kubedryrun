"""Takes the pictures of the demo and writes down how long each one is shown. record.sh starts it.

The times have nothing to do with the real ones: waiting is cut, and a text stays as long as somebody needs to read it.
"""

import re
import time
from pathlib import Path

from playwright.sync_api import Error, Frame, Page, sync_playwright

FRAMES = Path("/frames")
PAGE = "http://localhost:8000"  # as the engine's own container sees it
TASK = "museum"  # the namespace of the task that is solved here
ANSWER = [
    ("ssh ckad01", "candidate@ckad01:~$"),
    ("k -n museum expose deployment tickets --port=8080 --target-port=80", "service/tickets exposed"),
    ('k -n museum create ingress tickets --class=nginx --rule="museum.localhost/*=tickets:8080"', "tickets created"),
    ("curl http://museum.localhost", "Two tickets for the museum"),
]


class Film:
    def __init__(self, page: Page):
        self.page, self.count, self.list = page, 0, "page.list"

    def show(self, seconds: float) -> None:
        """One picture. The seconds are a multiple of 0.04, because ffmpeg counts pictures in 25ths of a second."""
        self.count += 1
        name = f"{self.count:04}.png"
        self.page.screenshot(path=FRAMES / name)
        with (FRAMES / self.list).open("a") as file:
            file.write(f"file {name}\nduration {seconds}\n")

    def scroll_to(self, heading: str) -> None:
        title = self.page.get_by_role("heading", name=heading)
        title.evaluate("title => scrollTo(0, title.getBoundingClientRect().top + scrollY - 24)")


def choose(film: Film) -> None:
    film.show(2.4)
    film.scroll_to("Certified Kubernetes Application Developer")
    film.show(1.6)
    film.page.get_by_role("button", name="Start the exam Certified Kubernetes Application Developer").click()


def wait_for_the_exam(film: Film) -> None:
    """Only the steps, not the time between them."""
    before = None
    while True:
        time.sleep(0.2)
        try:
            if film.page.locator("#question").count():
                return
            lines = film.page.locator("#lines").inner_text(timeout=1000)
        except Error:
            continue  # the next page is just coming
        if lines != before:
            film.show(0.16)
        before = lines


def command(film: Film, log: str) -> None:
    """The first pictures of the demo, drawn in the terminal emulator of the exam page. So they are taken later."""
    film.list = "command.list"
    film.page.goto(f"{PAGE}/terminal/")
    terminal = film.page.main_frame
    ready(terminal)
    terminal.evaluate("() => { term.options.fontSize = 17; dispatchEvent(new Event('resize')); }")
    time.sleep(1)  # the shell behind it draws its prompt once more
    terminal.evaluate("() => term.reset()")
    write(terminal, "$ ")
    film.show(0.6)
    for letter in "./dryrun open":
        write(terminal, letter)
        film.show(0.08)
    film.show(0.4)
    write(terminal, "\r\n" + log)
    film.show(1.6)
    film.list = "page.list"
    film.page.goto(PAGE)


def ready(terminal: Frame) -> None:
    terminal.wait_for_function("() => window.term?.buffer.active.getLine(0)?.translateToString(true).endsWith('$ ')")
    terminal.evaluate("() => { term.options.cursorBlink = false; }")


def write(terminal: Frame, text: str) -> None:
    terminal.evaluate("text => new Promise(done => term.write(text, done))", text)


def solve(film: Film) -> None:
    page = film.page
    page.goto(PAGE)
    page.wait_for_selector("#left:not(:empty)")
    assert TASK in page.locator("#question").inner_text(), "The seed gives another first task now. Look for a new one."
    terminal = page.locator("iframe").element_handle().content_frame()
    ready(terminal)
    page.frame_locator("iframe").locator(".xterm-helper-textarea").focus()
    film.show(3.2)
    for command, answer in ANSWER:
        for at in range(0, len(command), 2):
            page.keyboard.type(command[at : at + 2])
            time.sleep(0.1)
            film.show(0.08)
        page.keyboard.press("Enter")
        wait_for(terminal, answer)
        film.show(1)
    film.show(1.4)


def wait_for(terminal: Frame, text: str) -> None:
    """xterm.js draws on a canvas, so its own memory is asked."""
    terminal.wait_for_function(
        """text => { const b = term.buffer.active; let s = "";
        for (let i = 0; i < b.length; i++) s += b.getLine(i).translateToString(true) + "\\n"; return s.includes(text); }""",
        arg=text,
    )
    time.sleep(0.5)  # for the next prompt


def skim(film: Film) -> None:
    """A short look at the next tasks. solve.py solves them in the meantime."""
    for _ in range(3):
        film.page.get_by_role("button", name="Next task").click()
        film.show(0.6)
        time.sleep(20)  # the report says how long a task was open
    limit = time.monotonic() + 300
    while not (FRAMES / "solved").exists():
        assert time.monotonic() < limit, "solve.py has not solved the other tasks"
        time.sleep(1)


def end(film: Film) -> None:
    page = film.page
    page.get_by_role("button", name="End exam").click()
    film.show(1.6)
    page.get_by_role("button", name="End and grade").click()
    page.get_by_role("heading", name="Grading your exam").wait_for()
    film.show(1)
    page.get_by_role("heading", name=re.compile("Passed with|Failed with")).wait_for(timeout=180_000)
    film.show(3.2)
    film.scroll_to("Your tasks")
    film.show(4.4)


def go_back(film: Film) -> None:
    film.page.get_by_role("button", name="Back to the start page").click()
    film.page.get_by_role("heading", name="Practice exams").wait_for()
    film.scroll_to("Certified Kubernetes Application Developer")
    film.show(3)
    film.scroll_to("Earlier exams")
    film.show(3.6)
    film.show(0.04)  # the same picture again, because ffmpeg forgets how long the last one is shown


with sync_playwright() as playwright:
    # Two dots for each pixel, so the text stays sharp. With device_scale_factor, the terminal would be empty.
    browser = playwright.chromium.launch(args=["--force-device-scale-factor=2", "--window-size=920,575"])
    page = browser.new_page(no_viewport=True)
    log = (FRAMES / "start.txt").read_bytes().decode()  # read_text() would change the ends of the lines
    address = re.search(r"/\?key=\S+", log)[0]
    page.goto(PAGE + address)
    film = Film(page)
    choose(film)
    wait_for_the_exam(film)
    (FRAMES / "started").touch()
    solve(film)
    skim(film)
    end(film)
    command(film, re.sub(r"key=\S+", "key=...", log))
    go_back(film)
    browser.close()
(FRAMES / "done").touch()
