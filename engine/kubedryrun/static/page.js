// The question, the clock and the buttons of the exam page. The terminal is a frame of its own.
"use strict";

const data = JSON.parse(document.getElementById("data").textContent);
const exam = data.mode === "exam";
const $ = (selector) => document.querySelector(selector);
let state = data.state || {};
let current = state.current || 1;
let asked = performance.now(); // when the state came from the server
let leaving = false;

async function post(path) {
  const answer = await fetch(path, { method: "POST" }).catch(() => {
    throw new Error("kubedryrun does not answer. Is ./dryrun still running?");
  });
  const found = await answer.json().catch(() => ({}));
  if (!answer.ok) throw Object.assign(new Error(found.problem || "kubedryrun has a problem. ./dryrun shows it."), found);
  return found;
}

function reload() {
  leaving = true;
  location.reload();
}

// Asks a question. The answer is true or false.
function ask(title, text, yes, no) {
  const box = $("#ask");
  box.querySelector("h2").textContent = title;
  box.querySelector("p").textContent = text;
  const [first, second] = box.querySelectorAll("button");
  first.textContent = yes;
  second.textContent = no;
  second.hidden = !no;
  box.returnValue = "no";
  box.showModal();
  return new Promise((done) => box.addEventListener("close", () => done(box.returnValue === "yes"), { once: true }));
}

const tell = (title, text) => ask(title, text, "OK", "");

// Shows that a button is working, and what went wrong.
async function busy(button, text, action) {
  const before = button.textContent;
  button.disabled = true;
  button.textContent = text;
  try {
    return await action();
  } catch (error) {
    if (error.rebuild) return offerRebuild(error);
    await tell("That did not work", error.message);
  } finally {
    button.disabled = false;
    button.textContent = before;
    if (exam) show();
  }
}

// --- the task ---

function show() {
  const task = data.tasks[current - 1];
  $("#ssh").textContent = `ssh ${task.host}`;
  if ($("#question").dataset.number !== String(current)) {
    $("#question").innerHTML = task.question; // made by the server, which shows HTML in a question as text
    $("#question").dataset.number = current;
    $(".task").scrollTop = 0;
    for (const link of document.querySelectorAll("#question a")) Object.assign(link, { target: "_blank", rel: "noopener" });
  }
  for (const code of document.querySelectorAll(".task code")) Object.assign(code, { tabIndex: 0, title: "Click to copy" });
  if (!exam) return;
  const flags = new Set(state.flags);
  for (const button of document.querySelectorAll("[data-open]")) {
    const number = Number(button.dataset.open);
    button.setAttribute("aria-current", number === current ? "true" : "false");
    button.classList.toggle("flagged", flags.has(number));
    button.setAttribute("aria-label", `Task ${number}${flags.has(number) ? ", flagged" : ""}`);
  }
  $("#flag").setAttribute("aria-pressed", flags.has(current));
  $("#flag").textContent = flags.has(current) ? "Remove flag" : "Flag";
  $("#previous").disabled = current === 1;
  $("#next").disabled = current === data.tasks.length;
}

async function open(number) {
  current = number;
  show();
  take(await post(`/open/${number}`));
}

async function copy(code) {
  await navigator.clipboard.writeText(code.textContent);
  code.classList.add("copied");
  setTimeout(() => code.classList.remove("copied"), 900);
}

$(".task").addEventListener("click", (event) => {
  const code = event.target.closest("code");
  if (code && !String(getSelection())) copy(code);
});
$(".task").addEventListener("keydown", (event) => {
  if (event.key === "Enter" && event.target.matches("code")) copy(event.target);
});

// --- the clock ---

function take(found) {
  state = found;
  asked = performance.now();
  if (exam && state.state !== "running") reload();
  else if (exam) show();
}

function tick() {
  const left = Math.max(0, state.left - Math.floor((performance.now() - asked) / 1000));
  const parts = [Math.floor(left / 3600), Math.floor(left / 60) % 60, left % 60];
  $("#left").textContent = `${parts[0]}:${String(parts[1]).padStart(2, "0")}:${String(parts[2]).padStart(2, "0")}`;
  $(".clock").classList.toggle("low", left < 600);
  $(".elapsed").style.width = `${100 - (100 * left) / state.limit}%`;
}

async function follow() {
  try {
    const answer = await fetch("/state");
    if (!answer.ok) throw new Error();
    take(await answer.json());
    $("#lost").hidden = true;
  } catch {
    $("#lost").hidden = false;
    asked = performance.now(); // the clock on the server has stopped too
  }
}

// --- the exam ---

async function reset() {
  const clock = data.tasks[current - 1].own
    ? "This task has a cluster of its own. It is put back, which takes up to a minute and a half. The clock stops for that time. "
    : "The other tasks keep theirs, and the clock keeps running. ";
  const text = `This deletes your work on this task. ${clock}The real exam has no button for this, as far as we know.`;
  if (!(await ask(`Start task ${current} again?`, text, "Start again", "Keep my work"))) return;
  const found = await busy($("#reset"), "Starting again", () => post(`/reset/${current}`));
  if (found?.strays?.length) {
    await tell("The task starts again", `These belong to no task, so they were not deleted: ${found.strays.join(", ")}`);
  }
}

async function offerRebuild(error) {
  const others = data.tasks.filter((task) => task.host === error.rebuild).map((task) => task.number);
  const text =
    `${error.message} You can have ${error.rebuild} built again. That deletes your work on the tasks ` +
    `${others.join(", ")}. It takes a few minutes, and the clock stops for that time.`;
  if (!(await ask("This task cannot be reset", text, `Build ${error.rebuild} again`, "Leave it as it is"))) return;
  $("#reset").textContent = "Building";
  try {
    take(await post(`/rebuild/${error.rebuild}`));
  } catch (problem) {
    await tell("That did not work", problem.message);
  }
}

async function end() {
  const flags = state.flags.length;
  const open = flags ? `${flags} ${flags === 1 ? "task is" : "tasks are"} still flagged. ` : "";
  const text = `${open}You have ${$("#left").textContent} left. After this you cannot change anything any more.`;
  if (await ask("End the exam?", text, "End and grade", "Keep working")) take(await post("/end"));
}

// --- practice ---

function element(tag, text, name) {
  return Object.assign(document.createElement(tag), { textContent: text || "", className: name || "" });
}

function report(found) {
  const list = element("ul", "", "checks");
  for (const check of found.checks) {
    const item = element("li", "", check.passed ? "passed" : "failed");
    const points = `${check.points} ${check.points === 1 ? "point" : "points"}`;
    item.append(element("span", `${check.passed ? "Passed" : "Failed"}, ${points}:`), ` ${check.title}`);
    if (!check.passed) item.append(element("pre", check.reason));
    list.append(item);
  }
  const verdict = found.problem ? `Not graded: ${found.problem}` : `${found.points} of ${found.total} points`;
  $("#result").replaceChildren(element("h2", found.full ? `Solved, ${verdict}` : verdict), list);
  if (!found.attempted) $("#result").append(element("p", "You changed nothing, so this does not count as an attempt."));
}

function practice() {
  const on = (id, text, action) => $(id)?.addEventListener("click", (event) => busy(event.currentTarget, text, action));
  on("#check", "Checking", async () => report(await post("/check")));
  on("#solution", "Loading", async () => {
    const found = await post("/solution");
    $("#result").replaceChildren(element("h2", "Solution"), element("pre", found.solution));
  });
  on("#leave", "Loading", async () => {
    await post("/leave");
    reload();
  });
  $("#again").addEventListener("click", async (event) => {
    const button = event.currentTarget;
    if (!(await ask("Start again?", "This deletes your work on this task.", "Start again", "Keep my work"))) return;
    await busy(button, "Starting again", () => post("/again"));
    $("#result").replaceChildren();
  });
}

// --- the width of the question ---

const divider = $(".divider");
const width = (part) => {
  const share = Math.min(70, Math.max(20, part));
  document.documentElement.style.setProperty("--question", `${share}%`);
  localStorage.setItem("question", share);
};
width(Number(localStorage.getItem("question")) || 42);
divider.addEventListener("pointerdown", (event) => divider.setPointerCapture(event.pointerId));
divider.addEventListener("pointermove", (event) => {
  if (divider.hasPointerCapture(event.pointerId)) width((100 * event.clientX) / innerWidth);
});
divider.addEventListener("keydown", (event) => {
  const step = { ArrowLeft: -2, ArrowRight: 2 }[event.key];
  if (step) width(Number(localStorage.getItem("question")) + step);
});

// --- start ---

if (exam) {
  for (const button of document.querySelectorAll("[data-open]")) {
    button.addEventListener("click", () => open(Number(button.dataset.open)));
  }
  $("#previous").addEventListener("click", () => open(current - 1));
  $("#next").addEventListener("click", () => open(current + 1));
  $("#flag").addEventListener("click", async () => take(await post(`/flag/${current}`)));
  $("#reset").addEventListener("click", reset);
  $("#end").addEventListener("click", end);
  setInterval(tick, 250);
  setInterval(follow, 3000);
  tick();
} else {
  practice();
}
show();

// Ctrl+W closes a tab, and it is easy to press in a terminal
addEventListener("beforeunload", (event) => {
  if (!leaving) event.preventDefault();
});
