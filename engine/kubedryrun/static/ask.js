// What all pages share: sending a button to the server, and asking before something is lost.
"use strict";

async function post(path) {
  const answer = await fetch(path, { method: "POST" }).catch(() => {
    throw new Error("kubedryrun does not answer. Is ./dryrun still running?");
  });
  const found = await answer.json().catch(() => ({}));
  if (!answer.ok) throw Object.assign(new Error(found.problem || "kubedryrun has a problem. ./dryrun shows it."), found);
  return found;
}

// Asks a question. The answer is true or false.
function ask(title, text, yes, no) {
  const box = document.getElementById("ask");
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
