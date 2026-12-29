"""What a learner does in the browser. run.sh starts it, once for each part."""

import re
import sys
import time

from playwright.sync_api import Page, expect, sync_playwright

BOIL = "kubectl -n kettle create configmap water --from-literal=temperature=100"
POUR = "kubectl -n pouring get secret can -o jsonpath='{.data.litres}' | base64 -d > /opt/course/pouring/litres.txt"
SERVE = "kubectl -n teatable run cup --image=busybox:1.37 --command -- sleep 3600"
SOLUTIONS = {"kettle": BOIL, "pouring": POUR, "teatable": SERVE}


def picture(page: Page, name: str) -> None:
    page.screenshot(path=f"/pictures/{name}.png")


def shows(page: Page, text: str) -> None:
    """Waits until the terminal shows a text. xterm.js draws on a canvas, so its own memory is asked."""
    terminal = page.frame_locator("iframe").locator("body")
    read = """() => { const b = window.term.buffer.active; let s = "";
      for (let i = 0; i < b.length; i++) s += b.getLine(i).translateToString(true) + "\\n"; return s; }"""
    end = time.monotonic() + 30
    while text not in (seen := terminal.evaluate(read)):
        assert time.monotonic() < end, f"{text!r} is not in the terminal:\n{seen}"
        time.sleep(0.2)


def type_in(page: Page, text: str) -> None:
    page.frame_locator("iframe").locator(".xterm-helper-textarea").focus()
    page.keyboard.type(text + "\n")


def seconds(page: Page) -> int:
    hours, minutes, rest = map(int, page.locator("#left").inner_text().split(":"))
    return hours * 3600 + minutes * 60 + rest


def solve(page: Page) -> None:
    """Reads the question, logs in to the host and types the solution."""
    question = page.locator("#question").inner_text()
    host = page.locator("#ssh").inner_text()
    type_in(page, host)
    shows(page, f"candidate@{host.removeprefix('ssh ')}:~$")
    solution = next(text for space, text in SOLUTIONS.items() if space in question)
    type_in(page, f"{solution} && echo do''ne; exit")
    shows(page, "done")


def first(page: Page) -> None:
    """Solves one task, flags the other one, and closes the page in the middle of the exam."""
    page.wait_for_selector("#left:not(:empty)")
    assert 1700 < seconds(page) <= 1800
    shows(page, "candidate@base:~$")
    picture(page, "exam")
    solve(page)
    picture(page, "exam-solved")
    type_in(page, "exit")  # once too often, so base ends too
    shows(page, "logout")
    page.frame_locator("iframe").get_by_text("Reconnect").wait_for()
    type_in(page, "")
    shows(page, "candidate@base:~$")

    page.get_by_role("button", name="Next task").click()
    expect(page.get_by_role("button", name="Next task")).to_be_disabled()
    page.get_by_role("button", name="Flag").click()
    expect(page.get_by_role("button", name="Task 2, flagged")).to_have_attribute("aria-current", "true")
    page.get_by_role("button", name="Start again").click()
    picture(page, "exam-reset")
    page.get_by_role("button", name="Keep my work").click()

    type_in(page, "mark=tea$((40+2))")
    left = seconds(page)
    page.reload()
    expect(page.get_by_role("button", name="Task 2, flagged")).to_have_attribute("aria-current", "true")
    assert left - 15 < seconds(page) <= left
    shows(page, "candidate@base:~$")
    type_in(page, "echo $mark")
    shows(page, "tea42")  # so it is the same shell as before
    page.emulate_media(color_scheme="dark")
    picture(page, "exam-dark")
    page.emulate_media(color_scheme="light")
    page.set_viewport_size({"width": 700, "height": 900})
    picture(page, "exam-narrow")


def second(page: Page) -> None:
    """Goes on after a restart: ends the exam, reads the report, and tries a task again."""
    expect(page.get_by_role("button", name="Task 2, flagged")).to_have_attribute("aria-current", "true")
    page.get_by_role("button", name="Previous task").click()
    page.get_by_role("button", name="End exam").click()
    expect(page.get_by_role("dialog")).to_contain_text("1 task is still flagged")
    picture(page, "exam-end")
    page.get_by_role("button", name="End and grade").click()
    page.get_by_role("heading", name="Grading your exam").wait_for()
    picture(page, "grading")
    page.get_by_role("heading", name=re.compile("Passed with|Failed with")).wait_for(timeout=120_000)
    points = page.locator("summary .points").all_inner_texts()
    earned, total = points[0].split(" of ")
    assert earned == total and points[1].startswith("0 of"), points
    picture(page, "report")
    page.screenshot(path="/pictures/report-whole.png", full_page=True)
    page.emulate_media(color_scheme="dark")
    picture(page, "report-dark")
    page.emulate_media(color_scheme="light")

    untouched = page.locator("main > details").nth(1)
    expect(untouched.get_by_role("button", name="Try again")).to_be_hidden()
    untouched.locator("summary").first.click()
    untouched.get_by_role("button", name="Try again").click()
    page.get_by_role("button", name="Check").wait_for(timeout=120_000)
    solve(page)
    page.get_by_role("button", name="Check").click()
    expect(page.locator("#result h2")).to_contain_text("Solved", timeout=60_000)
    picture(page, "report-practice")
    page.get_by_role("button", name="Back to the report").click()
    page.get_by_role("heading", name=re.compile("Passed with|Failed with")).wait_for()


def practice(page: Page) -> None:
    """One question without a clock: looks at the solution, types it, and checks."""
    page.get_by_role("button", name="Check").click()
    expect(page.locator("#result h2")).to_contain_text("0 of 4 points", timeout=60_000)
    expect(page.locator("#result")).to_contain_text("You changed nothing")
    picture(page, "practice-nothing")
    page.get_by_role("button", name="Show solution").click()
    expect(page.locator("#result > pre")).to_contain_text("create configmap")
    solve(page)
    page.get_by_role("button", name="Check").click()
    expect(page.locator("#result h2")).to_contain_text("Solved, 4 of 4 points", timeout=60_000)
    picture(page, "practice-solved")


def main(part: str, address: str) -> None:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 1360, "height": 800})
        wrong = []
        page.on("pageerror", lambda error: wrong.append(str(error)))
        page.on("console", lambda message: message.type == "error" and wrong.append(message.text))
        page.on("dialog", lambda dialog: dialog.accept())  # "leave this page?"
        page.goto(address)
        try:
            {"first": first, "second": second, "practice": practice}[part](page)
        except BaseException:
            picture(page, f"{part}-failed")
            raise
        assert not wrong, wrong
        browser.close()


main(*sys.argv[1:])
