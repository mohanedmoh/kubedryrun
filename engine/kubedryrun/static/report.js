// The report, and the short wait before it.
"use strict";

for (const domain of document.querySelectorAll("[style-weight]")) domain.style.flexGrow = domain.getAttribute("style-weight");
for (const part of document.querySelectorAll("[data-height]")) part.style.height = `${part.dataset.height}%`;

for (const button of document.querySelectorAll("[data-post]")) {
  button.addEventListener("click", async () => {
    button.disabled = true;
    const wait = document.getElementById("wait");
    wait.hidden = !button.dataset.post.startsWith("/practise");
    const answer = await fetch(button.dataset.post, { method: "POST" }).catch(() => null);
    if (answer?.ok) return location.assign("/");
    const found = answer ? await answer.json().catch(() => ({})) : { problem: "kubedryrun does not answer. Is ./dryrun still running?" };
    wait.hidden = false;
    wait.textContent = found.problem || "kubedryrun has a problem. ./dryrun shows it.";
    button.disabled = false;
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
