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
  debounce = setTimeout(save, 300);
}

async function request(action, changes = []) {
  const body = new FormData();
  body.set("grade_csrf_token", csrf);
  body.set("draft", JSON.stringify({action, generation: Number(workspace.dataset.generation), current, changes}));
  const response = await fetch(workspace.dataset.saveUrl, {
    method: "POST", body, signal: AbortSignal.timeout(8000),
  });
  if (response.status === 409) stale = true;
  if (!response.ok) throw new Error("Assessment request failed");
  return response.json();
}

function save() {
  clearTimeout(debounce);
  if (inFlight) return inFlight;
  if ((!dirty.size && (!resume || savedQuestion === current)) || leaving || stale) return Promise.resolve(!stale);
  indicate("Saving\u2026");
  inFlight = (async () => {
    try {
      const question = current;
      const result = await request("save", [...dirty.values()]);
      savedQuestion = question;
      if (result.complete) {
        redirect(result.url);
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
      indicate(stale ? "Open in another tab" : "Unable to save");
      return false;
    } finally {
      inFlight = null;
    }
  })();
  void inFlight.then(success => {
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
    while (dirty.size && !leaving) {
      if (!await save()) throw new Error("Pending changes");
    }
    if (!leaving) redirect((await request(action)).url);
  } catch {
    status.textContent = stale
      ? "This test was opened in another tab. Return to that tab to continue."
      : "Unable to finish saving. Try again, or continue the test.";
  } finally {
    if (!leaving) {
      committing = false;
      buttons.forEach(button => { button.disabled = false; });
    }
  }
}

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
    if (seconds === 0 && !leaving) {
      clearInterval(interval);
      redirect(workspace.dataset.resultsUrl);
    }
  };
  const interval = setInterval(tick, 250);
  tick();
}

retry.addEventListener("click", save);
window.addEventListener("beforeunload", event => {
  if (!leaving && dirty.size) event.preventDefault();
});
window.addEventListener("pageshow", event => {
  if (event.persisted) location.reload();
});
