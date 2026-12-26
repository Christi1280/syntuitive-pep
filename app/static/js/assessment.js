const workspace = document.querySelector(".test-workspace");
const panel = workspace.querySelector(".question-panel");
const navigatorPanel = workspace.querySelector(".paper-navigator");
const mobile = matchMedia("(max-width: 48rem)");
const buttons = new Map([...navigatorPanel.querySelectorAll("[data-count]")].map(button => [button.value.slice(5), button]));
const progressBar = document.querySelector("#paper-progress");
const progressCount = document.querySelector("#paper-completion strong");
const saveStatus = document.querySelector(".save-status");
const retry = document.querySelector(".save-retry");
const finish = document.querySelector("#finish-dialog");
const initialForm = panel.querySelector("form");
const csrf = initialForm.elements.grade_csrf_token.value;
const flag = panel.querySelector(".test-flag");
const instructions = panel.querySelector(".scenario-details");
const cachedQuestions = new Map();
const questionTemplates = new Map([...document.querySelectorAll("template[data-question]")].map(template => [template.dataset.question, template]));
const referenceTemplates = new Map([...document.querySelectorAll("template[data-reference]")].map(template => [template.dataset.reference, template]));
const materialTemplates = new Map([...document.querySelectorAll("template[data-material]")].map(template => [template.dataset.material, template]));
const materials = new Map([...panel.querySelectorAll("[data-material]")].map(node => [node.dataset.material, node]));
const cachedReferences = new Map();
const dirty = new Map();
let current = initialForm.elements.question.value;
const resume = document.body.hasAttribute("data-resume");
let savedQuestion = current;
let positionTimer;
let currentReference = panel.querySelector(".paper-sources");
let revision = 0;
let debounce;
let inFlight;
let committing = false;
let leaving = false;
let stale = false;
let ended = false;
let closing = false;
let settled = false;
let unsavedSince = 0;

navigatorPanel.open = !mobile.matches;
if (currentReference) currentReference.open = !mobile.matches;

function updateProgress() {
  // The bar moves with every answer box. The words count finished questions, as the test cover does.
  progressBar.value = [...buttons.values()].reduce((sum, button) => sum + Number(button.dataset.count), 0);
  progressCount.textContent = [...buttons.values()].filter(button => button.dataset.count === button.dataset.total).length;
}

function updateQuestionState(id, count, flagged) {
  const button = buttons.get(id);
  const complete = count === Number(button.dataset.total);
  const status = complete ? "Answered" : count ? "Partially answered" : "Unanswered";
  const label = flagged ? status + ", flagged for review" : status;
  button.dataset.count = count;
  button.title = label;
  button.classList.toggle("answered", complete);
  button.classList.toggle("partial", count > 0 && !complete);
  button.classList.toggle("flagged", flagged);
  button.setAttribute("aria-label", "Question " + button.dataset.questionLabel + ", " + label.toLowerCase());
  updateProgress();
}

function mountQuestion(id, focus = true) {
  if (id === current || !buttons.has(id)) return;
  const oldSource = panel.querySelector(".paper-source-slot").dataset.source;
  if (currentReference) cachedReferences.set(oldSource, {
    panel: currentReference,
    top: currentReference.querySelector(".paper-source-scroll").scrollTop,
  });
  currentReference?.remove();
  flag.remove();
  instructions.remove();
  const previous = document.createDocumentFragment();
  previous.append(...panel.childNodes);
  cachedQuestions.set(current, previous);
  const next = cachedQuestions.get(id) ?? questionTemplates.get(id).content.cloneNode(true);
  panel.append(next);
  const header = panel.querySelector(".test-question-header");
  header.append(flag);
  header.after(instructions);
  flag.querySelector("input").checked = buttons.get(id).classList.contains("flagged");
  const slot = panel.querySelector(".paper-source-slot");
  const source = slot.dataset.source;
  panel.classList.toggle("question-panel-narrow", !source);
  currentReference = null;
  if (source) {
    const cached = cachedReferences.get(source);
    currentReference = cached?.panel ?? referenceTemplates.get(source).content.firstElementChild.cloneNode(true);
    if (!cached) currentReference.open = !mobile.matches;
    const scroller = currentReference.querySelector(".paper-source-scroll");
    if (source !== oldSource) {
      for (const key of scroller.dataset.materials.split(",")) {
        if (!materials.has(key)) materials.set(key, materialTemplates.get(key).content.firstElementChild.cloneNode(true));
        scroller.append(materials.get(key));
      }
    }
    slot.append(currentReference);
    if (cached) scroller.scrollTop = cached.top;
  }
  buttons.get(current).classList.remove("current");
  buttons.get(current).removeAttribute("aria-current");
  current = id;
  buttons.get(id).classList.add("current");
  buttons.get(id).setAttribute("aria-current", "step");
  history.replaceState({question: id}, "");
  if (resume) {
    clearTimeout(positionTimer);
    positionTimer = setTimeout(save, 2000);
  }
  if (focus) panel.querySelector("#question-title").focus({preventScroll: true});
  if (focus && panel.getBoundingClientRect().top < workspace.previousElementSibling.getBoundingClientRect().bottom) {
    panel.scrollIntoView({block: "start"});
  }
  if (mobile.matches) navigatorPanel.open = false;
  for (const output of panel.querySelectorAll(".tally-marks")) renderTally(output);
}

if (history.state?.question) mountQuestion(history.state.question, false);

function renderTally(output) {
  const input = document.getElementById(output.getAttribute("for"));
  const count = Number(input.value);
  output.textContent = input.value !== "" && input.validity.valid
    ? ("||||\u2571 ").repeat(Math.floor(count / 5)) + "|".repeat(count % 5)
    : "";
}

for (const output of panel.querySelectorAll(".tally-marks")) renderTally(output);

function updateGraphic(input) {
  if (!input.id) return;
  for (const graphic of panel.querySelectorAll("[data-bar-for], .tally-marks")) {
    if (graphic.dataset.barFor === input.id) {
      const maximum = Number(graphic.dataset.maximum);
      const height = 210 * Math.min(maximum, Math.max(0, Number(input.value))) / maximum;
      graphic.setAttribute("height", height);
      graphic.setAttribute("y", 242 - height);
    } else if (graphic.getAttribute("for") === input.id) {
      renderTally(graphic);
    }
  }
}

function indicate(state) {
  // A number box holding other text has no value to save, so do not report it as saved.
  if (state === "All changes saved" && panel.querySelector("#paper-response input:invalid")) state = "Enter a valid number";
  saveStatus.textContent = state;
  retry.hidden = !state.startsWith("Unable") || stale;
}

function remember(form) {
  const values = {};
  for (const [name, value] of new FormData(form)) {
    if (!name.startsWith(current + ".") || !value.trim()) continue;
    if (form.elements.namedItem(name).validity?.valid === false) continue;
    (values[name] ??= []).push(value);
  }
  const flagged = form.elements.flagged.checked;
  const change = {id: current, revision: ++revision, flagged, values};
  dirty.set(current, change);
  updateQuestionState(current, Object.keys(values).length, flagged);
  if (stale) return;
  indicate("Saving\u2026");
  clearTimeout(debounce);
  // Wait for a short pause, but never more than two seconds while someone keeps typing.
  const now = performance.now();
  unsavedSince ||= now;
  debounce = setTimeout(save, Math.min(300, Math.max(0, unsavedSince + 2000 - now)));
}

async function request(action, changes = []) {
  const body = new FormData();
  body.set("grade_csrf_token", csrf);
  body.set("draft", JSON.stringify({action, generation: Number(workspace.dataset.generation), current, changes}));
  const response = await fetch(workspace.dataset.saveUrl, {
    method: "POST", body, signal: AbortSignal.timeout(8000),
  });
  if (response.status === 409) stale = true;
  ended = [400, 401, 403, 404].includes(response.status);
  if (!response.ok) throw new Error("Assessment request failed");
  return response.json();
}

function save() {
  clearTimeout(debounce);
  if (inFlight) return inFlight;
  if ((!dirty.size && (!resume || savedQuestion === current)) || leaving || stale || closing) return Promise.resolve(!stale);
  indicate("Saving\u2026");
  unsavedSince = 0;
  inFlight = (async () => {
    try {
      const question = current;
      const result = await request("save", [...dirty.values()]);
      savedQuestion = question;
      if (result.complete) {
        // The server closed the test before these answers arrived, so it did not take them.
        if (dirty.size) void closeTest();
        else redirect(result.url);
        return true;
      }
      for (const [id, saved] of Object.entries(result.saved)) {
        if (dirty.get(id)?.revision > saved.revision) continue;
        dirty.delete(id);
        updateQuestionState(id, saved.answered, saved.flagged);
      }
      if (!dirty.size) indicate("All changes saved");
      return true;
    } catch {
      indicate(stale ? "Open in another tab" : ended ? "Unable to save. Session ended" : "Unable to save");
      return false;
    } finally {
      inFlight = null;
    }
  })();
  void inFlight.then(success => {
    if (closing) return;
    if (success && dirty.size && !committing && !leaving) save();
    else if (success && resume && savedQuestion !== current && !committing && !leaving) {
      clearTimeout(positionTimer);
      positionTimer = setTimeout(save, 2000);
    }
  });
  return inFlight;
}

function redirect(url) {
  leaving = true;
  location.assign(url);
}

async function complete(action, dialog) {
  if (committing || leaving) return;
  committing = true;
  const status = dialog.querySelector(".dialog-save-status");
  const buttons = [...dialog.querySelectorAll("button")];
  buttons.forEach(button => { button.disabled = true; });
  status.textContent = "Saving changes\u2026";
  try {
    while (dirty.size && !leaving && !closing) {
      if (!await save()) throw new Error("Pending changes");
    }
    if (!leaving && !closing) redirect((await request(action)).url);
  } catch {
    status.textContent = stale
      ? "This test was opened in another tab. Return to that tab to continue."
      : ended ? "This test is closed or you have been logged out. Copy any new answers, then open the test again."
      : "Unable to finish saving. Try again, or continue the test.";
  } finally {
    if (!leaving) {
      committing = false;
      buttons.forEach(button => { button.disabled = false; });
    }
  }
}

const closed = document.querySelector("#ended-dialog");
let wake;

// "Question 3", "Questions 3 and 5" or "Questions 3, 5 and 8", in the order of the paper.
function questionNames(ids) {
  const labels = [...buttons].filter(([id]) => ids.includes(id)).map(([, button]) => button.dataset.questionLabel);
  return (labels.length === 1 ? "Question " : "Questions ") +
    (labels.length > 1 ? labels.slice(0, -1).join(", ") + " and " : "") + labels.at(-1);
}

function explain(heading, answers, next, {results = false, retrying = false, href, label} = {}) {
  closed.querySelector("h2").textContent = heading;
  closed.querySelector("#ended-answers").textContent = answers;
  closed.querySelector("#ended-next").textContent = next;
  closed.querySelector("#ended-retry").hidden = !retrying;
  const link = closed.querySelector("#ended-results");
  link.hidden = !results && !href;
  link.href = href || workspace.dataset.resultsUrl;
  link.textContent = label || "See Results";
  if (closed.open) return;
  for (const dialog of document.querySelectorAll("dialog[open]")) dialog.close();
  closed.showModal();
  closed.querySelector("h2").focus();
}

// Time is up, or the test was closed elsewhere. Only the server knows which answers it holds, so ask it before
// saying anything, and keep asking if the connection is down. Nothing is sent after the deadline.
async function closeTest() {
  if (closing || leaving) return;
  closing = true;
  clearTimeout(debounce);
  clearTimeout(positionTimer);
  workspace.inert = true;
  if (inFlight) await inFlight;
  for (let tries = 0; ; tries++) {
    const waiting = [...dirty.keys()];
    let state, response;
    try {
      response = await fetch(workspace.dataset.statusUrl, {headers: {"X-Background": "1"}, cache: "no-store", signal: AbortSignal.timeout(8000)});
      if (response.ok) state = await response.json();
    } catch { /* No connection. */ }
    if (state && !state.complete) {
      // This device's clock is a little ahead of the server's.
      await new Promise(resolve => setTimeout(resolve, Math.min(5000, (state.remaining_ms ?? 1000) + 200)));
      continue;
    }
    if (state) {
      const same = state.generation === Number(workspace.dataset.generation);
      const lost = waiting.filter(id => !same || !(state.saved[id] >= dirty.get(id).revision));
      settled = true;
      if (!lost.length) return redirect(state.url);
      return explain(state.expired ? "Time is up" : "This test was already submitted",
        `Your last changes to ${questionNames(lost)} did not reach us in time, so they are not counted. Every answer saved before that was submitted.`,
        "Your results are ready.", {results: true});
    }
    if (response && [401, 403, 404, 410].includes(response.status)) {
      settled = true;
      let out = false;
      if (resume) try { out = (await fetch("/session", {cache: "no-store"})).status === 401; } catch { /* Say what is known. */ }
      return out
        ? explain("You have been logged out", "Answers saved before then are safe and were submitted when time ran out.", "Log in to see your results in History.", {href: "/login", label: "Log In"})
        : explain("This test is closed", "It is no longer open to you. Your teacher may have stopped sharing it, or this browser’s session has ended.", "", {href: resume ? "/dashboard?view=history" : "/practice", label: resume ? "Go to History" : "Go to Practice Tests"});
    }
    explain("Time is up", waiting.length
      ? `We can’t reach Syntech Academy, so we don’t know yet whether your last changes to ${questionNames(waiting)} were saved.`
      : "All your answers were saved.",
      "Reconnecting. Your results will be ready once you are back online. You can also close this page and find them later" + (resume ? " in History." : " in this browser."), {retrying: true});
    await new Promise(resolve => {
      wake = resolve;
      setTimeout(resolve, Math.min(30000, 2000 * 2 ** tries));
    });
  }
}
closed.addEventListener("cancel", event => event.preventDefault());
closed.querySelector("#ended-retry").addEventListener("click", () => {
  closed.querySelector("#ended-next").textContent = "Trying again\u2026";
  wake?.();
});
window.addEventListener("online", () => wake?.());
document.addEventListener("session:ended", event => { if (dirty.size || closing) event.preventDefault(); });

function renderFinishCounts() {
  const stats = {total: buttons.size, answered: 0, unanswered: 0, partial: 0, flagged: 0};
  for (const button of buttons.values()) {
    const count = Number(button.dataset.count);
    stats[!count ? "unanswered" : count === Number(button.dataset.total) ? "answered" : "partial"]++;
    if (button.classList.contains("flagged")) stats.flagged++;
  }
  for (const item of finish.querySelectorAll("[data-stat]")) item.textContent = stats[item.dataset.stat];
}

document.addEventListener("input", event => {
  const input = event.target;
  if (input.form?.id !== "paper-response") return;
  updateGraphic(input);
  remember(input.form);
});

// Enter would press the form's first button, which is Previous.
document.addEventListener("keydown", event => {
  if (event.key === "Enter" && event.target.matches("#paper-response input")) event.preventDefault();
});

document.addEventListener("click", event => {
  const button = event.target.closest("button");
  if (!button) return;
  if (button.dataset.dialog) {
    const dialog = document.getElementById(button.dataset.dialog);
    if (dialog === finish) renderFinishCounts();
    dialog.querySelector(".dialog-save-status").textContent = "";
    dialog.showModal();
  } else if (button.hasAttribute("data-close")) {
    button.closest("dialog").close();
  }
});

for (const dialog of document.querySelectorAll("dialog")) {
  dialog.addEventListener("cancel", event => {
    if (committing) event.preventDefault();
  });
}

document.addEventListener("submit", event => {
  if (event.target.id !== "paper-response") return;
  event.preventDefault();
  if (committing || leaving) return;
  const action = event.submitter?.value;
  if (action?.startsWith("goto:")) mountQuestion(action.slice(5));
  else if (action === "exit" || action === "submit") {
    const dialog = event.submitter.closest("dialog");
    if (dialog?.open) complete(action, dialog);
  }
});

if (workspace.dataset.remainingMs !== undefined) {
  const timer = document.querySelector("#paper-time");
  const warning = document.querySelector("#paper-time-warning");
  const navigation = performance.getEntriesByType("navigation")[0];
  const end = (navigation?.responseStart || performance.now()) + Number(workspace.dataset.remainingMs);
  let milestone = "";
  const tick = () => {
    const seconds = Math.max(0, Math.ceil((end - performance.now()) / 1000));
    const pad = value => String(value).padStart(2, "0");
    const minutes = Math.floor(seconds / 60);
    timer.textContent = (minutes >= 60 ? Math.floor(minutes / 60) + ":" : "") + pad(minutes % 60) + ":" + pad(seconds % 60);
    timer.parentElement.classList.toggle("low-time", seconds < 300);
    timer.parentElement.classList.toggle("urgent-time", seconds < 60);
    const nextMilestone = seconds < 60 ? "Less than one minute remaining." : seconds < 300 ? "Less than five minutes remaining." : "";
    if (nextMilestone !== milestone) warning.textContent = milestone = nextMilestone;
    // The server accepts nothing after the deadline, so send unsaved typing just before it.
    if (seconds > 0 && seconds <= 3 && dirty.size && !inFlight) save();
    if (seconds === 0 && !leaving) {
      clearInterval(interval);
      void closeTest();
    }
  };
  const interval = setInterval(tick, 250);
  tick();
}

retry.addEventListener("click", save);
window.addEventListener("online", save);
window.addEventListener("beforeunload", event => {
  if (!leaving && !settled && dirty.size) event.preventDefault();
});
window.addEventListener("pageshow", event => {
  if (event.persisted) location.reload();
});
