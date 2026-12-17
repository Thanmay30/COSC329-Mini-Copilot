const PREDICT_DELAY_MS = 150;
const PROJECT_NAME = "COSC 329 Mini-Copilot";

const KEYWORDS = new Set(
  "False None True and as assert async await break class continue def del elif else except finally for from global if import in is lambda nonlocal not or pass raise return try while with yield".split(" ")
);

const sourceEl = document.getElementById("source");
const backdrop = document.getElementById("backdrop");
const picker = document.getElementById("model-picker");
const resetButton = document.getElementById("reset-demo");
const compareEl = document.getElementById("compare");
const statusEl = document.getElementById("status");
const errorLine = document.getElementById("error-line");
const loadHeading = document.getElementById("load-heading");
const loadErrors = document.getElementById("load-errors");
const projectName = document.getElementById("project-name");
const activeModel = document.getElementById("active-model");
const modelOrder = document.getElementById("model-order");

let requestSerial = 0;
let predictTimer = 0;
let lastSource = "";
let lastCaret = 0;

const state = {
  models: [],
  errors: [],
  activeModel: "",
  ghost: "",
  dismissed: false,
  suggestion: null,
  alternatives: [],
  compare: [],
  compareError: "",
  error: "",
  pending: false,
};

function isCurrentResponse(responseSerial) {
  return responseSerial === requestSerial;
}

function cursorIndex() {
  const pos = sourceEl.selectionStart;
  if (typeof pos !== "number") return sourceEl.value.length;
  return pos;
}

function escapeHtml(text) {
  return text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

function isIdentStart(ch) {
  return (ch >= "A" && ch <= "Z") || (ch >= "a" && ch <= "z") || ch === "_";
}

function isIdentPart(ch) {
  return isIdentStart(ch) || (ch >= "0" && ch <= "9");
}

function consumeString(source, start) {
  const quote = source[start];
  const triple = source.startsWith(quote + quote + quote, start);
  const delimiter = triple ? quote + quote + quote : quote;
  let index = start + delimiter.length;
  while (index < source.length) {
    if (source[index] === "\\") {
      index += 2;
      continue;
    }
    if (source.startsWith(delimiter, index)) return index + delimiter.length;
    index += 1;
  }
  return source.length;
}

function highlight(source) {
  let html = "";
  let plain = "";

  function flush() {
    if (!plain) return;
    html += escapeHtml(plain);
    plain = "";
  }

  let index = 0;
  while (index < source.length) {
    const ch = source[index];
    if (ch === "'" || ch === '"') {
      flush();
      const end = consumeString(source, index);
      html += '<span class="tok-string">' + escapeHtml(source.slice(index, end)) + "</span>";
      index = end;
      continue;
    }
    if (ch === "#") {
      flush();
      let end = source.indexOf("\n", index);
      if (end === -1) end = source.length;
      html += '<span class="tok-comment">' + escapeHtml(source.slice(index, end)) + "</span>";
      index = end;
      continue;
    }
    if (isIdentStart(ch)) {
      let end = index + 1;
      while (end < source.length && isIdentPart(source[end])) end += 1;
      const word = source.slice(index, end);
      if (KEYWORDS.has(word)) {
        flush();
        html += '<span class="tok-keyword">' + escapeHtml(word) + "</span>";
      } else {
        plain += word;
      }
      index = end;
      continue;
    }
    plain += ch;
    index += 1;
  }
  flush();
  return html;
}

function renderBackdrop() {
  const source = sourceEl.value;
  const cursor = Math.max(0, Math.min(cursorIndex(), source.length));
  const ghost = state.ghost || "";
  backdrop.innerHTML =
    highlight(source.slice(0, cursor)) +
    (ghost ? '<span class="ghost"></span>' : "") +
    highlight(source.slice(cursor));
  if (ghost) backdrop.querySelector(".ghost").textContent = ghost;
  syncScroll();
}

function syncScroll() {
  backdrop.style.transform =
    "translate(" + -sourceEl.scrollLeft + "px, " + -sourceEl.scrollTop + "px)";
}

function currentEntry() {
  return state.models.find((item) => item.id === state.activeModel) || null;
}

function formatNumber(value) {
  if (typeof value !== "number" || !Number.isFinite(value)) return "n/a";
  return String(value);
}

function formatProbability(value) {
  if (typeof value !== "number" || !Number.isFinite(value)) return "n/a";
  return String(value);
}

function probabilityLabel(suggestion) {
  const id = suggestion && suggestion.model_id ? suggestion.model_id : "";
  if (id.indexOf("letter-") === 0) return "first-character probability";
  if (id.indexOf("ast-") === 0) return "token probability at syntax key";
  const notes = suggestion && suggestion.notes ? suggestion.notes : "";
  if (id.indexOf("word-") === 0 && notes.indexOf("add-one") !== -1) {
    return "add-one token probability";
  }
  return "token probability";
}

function formatLatency(value) {
  if (typeof value !== "number" || !Number.isFinite(value)) return "n/a";
  return String(Math.round(value * 1000) / 1000);
}

function formatFlag(value) {
  if (value === true) return "true";
  if (value === false) return "false";
  return "n/a";
}

function formatBackoff(suggestion) {
  if (!suggestion || typeof suggestion.used_backoff !== "boolean") return "n/a";
  const flag = suggestion.used_backoff ? "yes" : "no";
  if (suggestion.backoff_order == null) return flag;
  return flag + ", order " + suggestion.backoff_order;
}

function setField(id, value, muted) {
  const node = document.getElementById(id);
  node.textContent = value;
  node.classList.toggle("muted", Boolean(muted));
}

function quotedToken(value) {
  if (typeof value !== "string") return "n/a";
  return JSON.stringify(value);
}

function renderInspector() {
  const suggestion = state.suggestion;
  errorLine.hidden = !state.error;
  errorLine.textContent = state.error || "";
  const probabilityHeading = document.getElementById("label-probability");
  if (probabilityHeading) {
    probabilityHeading.textContent = suggestion ? probabilityLabel(suggestion) : "token probability";
  }
  setField("field-model-id", suggestion && suggestion.model_id ? suggestion.model_id : "n/a", !suggestion);
  setField("field-context-size", suggestion ? formatNumber(suggestion.context_size) : "n/a", !suggestion);
  setField("field-backoff", suggestion ? formatBackoff(suggestion) : "n/a", !suggestion);
  setField("field-probability", suggestion ? formatProbability(suggestion.probability) : "n/a", !suggestion);
  setField("field-syntax-ok", suggestion ? formatFlag(suggestion.syntax_ok) : "n/a", !suggestion);
  setField(
    "field-grammar",
    suggestion && suggestion.grammar_status ? suggestion.grammar_status : "n/a",
    !suggestion || !suggestion.grammar_status
  );
  setField("field-latency", suggestion ? formatLatency(suggestion.latency_ms) : "n/a", !suggestion);
  setField("field-full-token", suggestion ? quotedToken(suggestion.full_token) : "n/a", !suggestion);
  setField("field-insert", suggestion ? quotedToken(suggestion.insert_text) : "n/a", !suggestion);
  setField("field-notes", suggestion && suggestion.notes ? suggestion.notes : "", false);
  setField("field-context", suggestion ? suggestion.context_preview || "" : "", false);
  renderAlternatives();
}

function renderAlternatives() {
  const box = document.getElementById("alternatives");
  if (!box) return;
  box.replaceChildren();
  const items = state.dismissed ? [] : state.alternatives || [];
  if (!items.length) {
    const empty = document.createElement("div");
    empty.className = "muted";
    empty.textContent = "No choices";
    box.appendChild(empty);
    return;
  }
  items.forEach((item, index) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "alternative";
    const label = item.source === "local-name" ? "used name" : "model";
    button.textContent = (index + 1) + ". " + item.full_token + " · " + label;
    button.addEventListener("click", () => acceptChoice(item.insert_text));
    box.appendChild(button);
  });
}

function renderLoadErrors() {
  loadErrors.replaceChildren();
  const items = state.errors.filter((item) => item && item.error);
  loadHeading.hidden = items.length === 0;
  for (const item of items) {
    const li = document.createElement("li");
    li.textContent = (item.id ? item.id + ": " : "") + item.error;
    loadErrors.appendChild(li);
  }
}

function renderCompare() {
  compareEl.replaceChildren();
  if (state.compareError) {
    const cell = document.createElement("div");
    cell.className = "compare-cell";
    const token = document.createElement("div");
    token.className = "compare-token compare-error";
    token.textContent = state.compareError;
    cell.appendChild(token);
    compareEl.appendChild(cell);
    return;
  }
  if (!state.compare.length) {
    const empty = document.createElement("div");
    empty.className = "compare-token muted";
    empty.textContent = "No loaded models.";
    compareEl.appendChild(empty);
    return;
  }
  for (const item of state.compare) {
    const cell = document.createElement("div");
    cell.className = "compare-cell";
    const id = document.createElement("div");
    id.className = "compare-id";
    id.textContent = item.id || item.model_id || "model";
    const token = document.createElement("div");
    token.className = "compare-token";
    if (item.error) {
      token.classList.add("compare-error");
      token.textContent = item.error;
    } else if (item.full_token) {
      token.textContent = item.full_token;
    } else {
      token.classList.add("muted");
      token.textContent = "(empty)";
    }
    cell.appendChild(id);
    cell.appendChild(token);
    compareEl.appendChild(cell);
  }
}

function renderChrome() {
  projectName.textContent = PROJECT_NAME;
  const entry = currentEntry();
  activeModel.textContent = state.activeModel || "n/a";
  let order = "n/a";
  if (state.suggestion && typeof state.suggestion.model_order === "number") {
    order = String(state.suggestion.model_order);
  } else if (entry && entry.n != null) {
    order = String(entry.n);
  }
  modelOrder.textContent = order;
  const bits = [];
  bits.push(state.pending ? "updating" : "ready");
  bits.push("caret " + cursorIndex());
  if (state.error) bits.push("error");
  statusEl.textContent = bits.join(" · ");
}

function render() {
  renderBackdrop();
  renderInspector();
  renderCompare();
  renderChrome();
  renderLoadErrors();
  sourceEl.placeholder = state.ghost ? "" : "Python source";
}

function modelLabel(entry) {
  const parts = [entry.id];
  if (entry.family) parts.push(entry.family);
  if (entry.n != null) parts.push("n=" + entry.n);
  if (entry.best) parts.push("best");
  if (!entry.loaded) parts.push("not loaded");
  return parts.join(" · ");
}

function fillPicker() {
  picker.replaceChildren();
  const entries = state.models.filter((item) => item.id);
  if (!entries.length) {
    const option = document.createElement("option");
    option.value = "";
    option.textContent = "no models";
    picker.appendChild(option);
    picker.value = "";
    return;
  }
  for (const entry of entries) {
    const option = document.createElement("option");
    option.value = entry.id;
    option.textContent = modelLabel(entry);
    picker.appendChild(option);
  }
  picker.value = state.activeModel;
}

function scheduleRefresh() {
  requestSerial += 1;
  const serial = requestSerial;
  state.pending = true;
  renderChrome();
  window.clearTimeout(predictTimer);
  predictTimer = window.setTimeout(() => {
    refresh(serial);
  }, PREDICT_DELAY_MS);
}

async function readBody(response) {
  const text = await response.text();
  if (!text) return {};
  try {
    return JSON.parse(text);
  } catch (err) {
    return { error: text.slice(0, 500) };
  }
}

async function refresh(serial) {
  const source = sourceEl.value;
  const cursor = cursorIndex();
  const model = state.activeModel;
  try {
    const comparePromise = fetch("/api/compare", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ source: source, cursor: cursor }),
    });
    const predictPromise = model
      ? fetch("/api/predict", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ source: source, cursor: cursor, model: model }),
        })
      : Promise.resolve(null);
    const [predictResponse, compareResponse] = await Promise.all([predictPromise, comparePromise]);
    if (!isCurrentResponse(serial)) {
      return;
    }
    const compareData = await readBody(compareResponse);
    if (!isCurrentResponse(serial)) {
      return;
    }
    if (!compareResponse.ok || compareData.error) {
      state.compare = [];
      state.compareError = compareData.error || "compare failed with HTTP " + compareResponse.status;
    } else {
      state.compare = compareData.suggestions || [];
      state.compareError = "";
    }
    if (!predictResponse) {
      state.suggestion = null;
      state.ghost = "";
      state.error = state.errors.length
        ? state.errors.map((item) => item.error).join("; ")
        : "no model is loaded";
    } else {
      const data = await readBody(predictResponse);
      if (!isCurrentResponse(serial)) {
        return;
      }
      if (!predictResponse.ok || data.error) {
        state.suggestion = null;
        state.ghost = "";
        state.alternatives = [];
        state.error = data.error || "predict failed with HTTP " + predictResponse.status;
      } else {
        state.suggestion = data;
        state.error = "";
        state.ghost = state.dismissed ? "" : data.insert_text || "";
        state.alternatives = Array.isArray(data.alternatives) ? data.alternatives : [];
      }
    }
    state.pending = false;
    render();
  } catch (err) {
    if (!isCurrentResponse(serial)) {
      return;
    }
    state.suggestion = null;
    state.ghost = "";
    state.alternatives = [];
    state.compare = [];
    state.error = err && err.message ? err.message : "request failed";
    state.pending = false;
    render();
  }
}

function onCaretActivity() {
  const source = sourceEl.value;
  const cursor = cursorIndex();
  if (source === lastSource && cursor === lastCaret) return;
  lastSource = source;
  lastCaret = cursor;
  state.dismissed = false;
  state.ghost = "";
  state.alternatives = [];
  state.suggestion = null;
  state.error = "";
  renderBackdrop();
  renderAlternatives();
  scheduleRefresh();
}

function dismissGhost() {
  state.dismissed = true;
  state.ghost = "";
  state.alternatives = [];
  render();
}

function caretAllowsInsert() {
  const start = sourceEl.selectionStart;
  const end = sourceEl.selectionEnd;
  if (typeof start !== "number" || start !== end) return false;
  const after = sourceEl.value.slice(start);
  if (!after) return true;
  const ch = after[0];
  if ((ch >= "A" && ch <= "Z") || (ch >= "a" && ch <= "z") || ch === "_" || (ch >= "0" && ch <= "9")) {
    return false;
  }
  return true;
}

function acceptChoice(insert) {
  if (!insert) return;
  if (state.pending) return;
  if (!caretAllowsInsert()) return;
  const start = sourceEl.selectionStart;
  const end = sourceEl.selectionEnd;
  const value = sourceEl.value;
  sourceEl.value = value.slice(0, start) + insert + value.slice(end);
  const next = start + insert.length;
  sourceEl.selectionStart = sourceEl.selectionEnd = next;
  lastSource = sourceEl.value;
  lastCaret = next;
  state.ghost = "";
  state.alternatives = [];
  state.dismissed = false;
  renderBackdrop();
  scheduleRefresh();
}

function acceptGhost() {
  const insert = state.ghost;
  if (!insert) return;
  if (state.pending) return;
  if (!caretAllowsInsert()) return;
  const start = sourceEl.selectionStart;
  const end = sourceEl.selectionEnd;
  const value = sourceEl.value;
  sourceEl.value = value.slice(0, start) + insert + value.slice(end);
  const next = start + insert.length;
  sourceEl.selectionStart = sourceEl.selectionEnd = next;
  lastSource = sourceEl.value;
  lastCaret = next;
  state.ghost = "";
  state.dismissed = false;
  renderBackdrop();
  scheduleRefresh();
}

async function loadDemo() {
  try {
    const response = await fetch("/api/demo");
    const data = await readBody(response);
    if (!response.ok || data.error || typeof data.source !== "string") {
      state.error = data.error || "demo file could not be read";
      state.ghost = "";
      state.suggestion = null;
      render();
      return;
    }
    sourceEl.value = data.source;
    const end = data.source.length;
    sourceEl.selectionStart = sourceEl.selectionEnd = end;
    lastSource = data.source;
    lastCaret = end;
    state.dismissed = false;
    state.ghost = "";
    state.suggestion = null;
    state.error = "";
    renderBackdrop();
    scheduleRefresh();
  } catch (err) {
    state.error = err && err.message ? err.message : "demo file could not be read";
    state.ghost = "";
    render();
  }
}

async function loadModels() {
  try {
    const response = await fetch("/api/models");
    const data = await readBody(response);
    if (!response.ok || data.error) {
      state.error = data.error || "could not list models";
      render();
      return;
    }
    state.models = data.models || [];
    state.errors = data.errors || [];
    const selectable = state.models.filter((item) => item.id);
    const firstLoaded = selectable.find((item) => item.loaded);
    state.activeModel = (firstLoaded || selectable[0] || {}).id || "";
    fillPicker();
    render();
    scheduleRefresh();
  } catch (err) {
    state.error = err && err.message ? err.message : "could not list models";
    render();
  }
}

sourceEl.addEventListener("input", onCaretActivity);
sourceEl.addEventListener("keyup", onCaretActivity);
sourceEl.addEventListener("click", onCaretActivity);
sourceEl.addEventListener("scroll", syncScroll);
document.addEventListener("selectionchange", () => {
  if (document.activeElement !== sourceEl) return;
  onCaretActivity();
});
sourceEl.addEventListener("keydown", (event) => {
  if (event.key === "Escape") {
    event.preventDefault();
    dismissGhost();
    return;
  }
  if (event.key === "Tab" && state.ghost && document.activeElement === sourceEl) {
    event.preventDefault();
    acceptGhost();
    return;
  }
  if (event.altKey && event.key >= "1" && event.key <= "4") {
    if (state.pending) {
      event.preventDefault();
      return;
    }
    if (document.activeElement !== sourceEl) return;
    const choice = (state.alternatives || [])[Number(event.key) - 1];
    if (choice && choice.insert_text) {
      event.preventDefault();
      acceptChoice(choice.insert_text);
    }
  }
});
picker.addEventListener("change", () => {
  state.activeModel = picker.value;
  state.dismissed = false;
  state.ghost = "";
  state.alternatives = [];
  state.suggestion = null;
  state.error = "";
  render();
  scheduleRefresh();
});
resetButton.addEventListener("click", loadDemo);

projectName.textContent = PROJECT_NAME;
render();
loadModels();
sourceEl.focus();
