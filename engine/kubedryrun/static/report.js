// The start page, the reports, and the two pages that wait for something.
"use strict";

for (const domain of document.querySelectorAll("[data-weight]")) domain.style.flexGrow = domain.dataset.weight;
for (const part of document.querySelectorAll("[data-height]")) part.style.setProperty("--part", `${part.dataset.height}%`);
for (const time of document.querySelectorAll("time")) {
  // The server does not know the time zone of the learner
  time.textContent = new Date(time.dateTime).toLocaleString("en-GB", { dateStyle: "medium", timeStyle: "short" });
}

for (const button of document.querySelectorAll("[data-post]")) {
  button.addEventListener("click", async () => {
    const { ask: title, text, yes, no } = button.dataset;
    if (title && !(await ask(title, text, yes, no))) return;
    button.disabled = true;
    try {
      await post(button.dataset.post);
      location.assign("/");
    } catch (error) {
      button.disabled = false;
      await tell("That did not work", error.message);
    }
  });
}

const graded = document.getElementById("graded");
if (graded) {
  const count = document.body.dataset.count;
  setInterval(async () => {
    const answer = await fetch("/state").catch(() => null);
    if (!answer?.ok) return void (graded.textContent = "kubedryrun does not answer. Start ./dryrun exam again, and grading goes on.");
    const state = await answer.json();
    graded.textContent = `${state.graded} of ${count} tasks are graded. This takes about a minute.`;
    if (state.state === "done" || state.graded === Number(count)) location.reload();
  }, 1000);
}

const lines = document.getElementById("lines");
if (lines) {
  let shown = "";
  setInterval(async () => {
    const answer = await fetch("/state").catch(() => null);
    if (!answer?.ok) return void (document.getElementById("notes").textContent = "kubedryrun does not answer. Is ./dryrun still running?");
    const state = await answer.json();
    if (state.state !== "starting") return location.replace("/");
    document.getElementById("time").textContent = `${Math.floor(state.seconds / 60)}:${String(state.seconds % 60).padStart(2, "0")}`;
    document.getElementById("notes").textContent = state.notes.join(" ");
    if (shown === (shown = JSON.stringify(state.lines))) return; // a screen reader would read them again
    lines.replaceChildren(
      ...state.lines.map(({ name, text, ready }) => {
        const item = Object.assign(document.createElement("li"), { className: ready ? "ready" : "" });
        item.append(Object.assign(document.createElement("span"), { textContent: name }), ` ${text}`);
        return item;
      }),
    );
  }, 1000);
}
