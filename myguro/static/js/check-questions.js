// Check by question, for the teacher: one question of an assignment for the whole class at once (opened from
// the results page). Typed answers (identification, fill in the blank) that did not get full points are grouped
// by the same answer, so one score can be given to every student who wrote it; short answers are one row per
// student. Nothing is saved until the teacher presses Save scores.

const assignmentId = document.querySelector("main").dataset.assignmentId;
const questionSelect = document.getElementById("question-select");
const saveButton = document.getElementById("save-button");
const saveStatus = document.getElementById("save-status");
const showScored = document.getElementById("show-scored");

let questions = []; // from /api/assignments/<id>/questions
let current = null; // the chosen question's answers, from .../questions/<id>/answers
let changes = new Map(); // submission id -> {points, feedback}: typed and not saved yet

const TYPE_NAMES = {
  short_answer: t("Short answer"),
  identification: t("Identification"),
  fill_blank: t("Fill in the blank"),
};

function el(tag, className = "", text = "") {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== "") element.textContent = text;
  return element;
}

// answerText(["India", ""]) -> "1) India   2) —"; answerText("Thales") -> "Thales"
function answerText(answer) {
  if (Array.isArray(answer)) return answer.map((item, index) => `${index + 1}) ${item || "—"}`).join("   ");
  return answer;
}

// keyText(question) -> "Taoism / Daoism", or "1) India   2) China" for fill in the blank, or the guide
function keyText(question) {
  if (question.type === "identification") return question.answer.join(" / ");
  if (question.type === "fill_blank") {
    return question.answer.map((accepted, index) => `${index + 1}) ${accepted.join(" / ")}`).join("   ");
  }
  return question.answer;
}

// pointsValue(input) -> 3, or null when the box is empty
function pointsValue(input) {
  return input.value.trim() === "" ? null : Number(input.value);
}

// studentsText(2) -> "2 students"
function studentsText(count) {
  return count === 1 ? t("1 student") : t("{count} students", { count });
}

function setSaveState() {
  saveButton.disabled = changes.size === 0;
  if (changes.size > 0) saveStatus.textContent = t("Not saved yet: {count}", { count: studentsText(changes.size) });
}

// remember(row, points, feedback) keeps a typed score as a change, or forgets it when it is back to what is saved
function remember(row, points, feedback) {
  if (points === row.points && feedback === row.feedback) changes.delete(row.submission_id);
  else changes.set(row.submission_id, { submission_id: row.submission_id, points, feedback });
  setSaveState();
}

function pointsInput(max, value, label) {
  const input = el("input", "form-control form-control-sm text-end");
  input.type = "number";
  input.min = 0;
  input.max = max;
  input.style.width = "5rem";
  input.value = value === null || value === undefined ? "" : value;
  input.setAttribute("aria-label", label);
  return input;
}

// --- Loading ------------------------------------------------------------------------

async function loadQuestions(keepId = null) {
  hideError("page-error");
  try {
    const response = await apiFetch(`/api/assignments/${assignmentId}/questions`);
    if (!response) return;
    const data = await response.json();
    if (!response.ok) throw new Error(data.error);
    questions = data.questions;
    document.getElementById("assignment-details").textContent = `${data.assignment.title} · ${data.assignment.class_name}`;
    document.getElementById("no-questions").classList.toggle("d-none", questions.length > 0);
    questionSelect.classList.toggle("d-none", questions.length === 0);
    questionSelect.replaceChildren(...questions.map((question) => {
      const option = el("option", "", `${question.number}. ${TYPE_NAMES[question.type]} · ` +
        (question.to_look_at ? t("{count} to look at", { count: question.to_look_at }) : t("done")));
      option.value = question.id;
      return option;
    }));
    questionSelect.disabled = questions.length === 0;
    if (questions.length === 0) return;
    // Start with the first question that still has answers to look at
    const first = questions.find((question) => question.to_look_at > 0) || questions[0];
    questionSelect.value = keepId || first.id;
    await loadAnswers();
  } catch (error) {
    showError("page-error", error.message || t("Cannot reach the server. Check your connection."));
  }
}

async function loadAnswers() {
  hideError("page-error");
  try {
    const response = await apiFetch(`/api/assignments/${assignmentId}/questions/${questionSelect.value}/answers`);
    if (!response) return;
    const data = await response.json();
    if (!response.ok) throw new Error(data.error);
    current = data;
    changes = new Map();
    setSaveState();
    draw();
  } catch (error) {
    showError("page-error", error.message || t("Cannot reach the server. Check your connection."));
  }
}

// --- Drawing ------------------------------------------------------------------------

function drawQuestion(question) {
  const detail = document.getElementById("question-detail");
  const key = keyText(question);
  const keyRow = el("div", "text-body-secondary mt-1");
  if (key) keyRow.append(question.type === "short_answer" ? t("Guide: ") : t("Key: "), el("span", "preserve-lines", key));
  detail.replaceChildren(
    el("div", "preserve-lines fs-6", `${question.number}. ${question.prompt}`),
    keyRow,
    el("div", "text-body-secondary mt-1", `${TYPE_NAMES[question.type]} · ${plural(question.points, "pt", "pts")}`));
}

// One group of typed answers written the same way: the answer, who wrote it, and one points box for all of them.
function groupRow(group, question) {
  const item = el("div", "list-group-item");
  const top = el("div", "d-flex flex-wrap justify-content-between align-items-start gap-2");
  const left = el("div");
  const answer = el("div", "fw-semibold preserve-lines", answerText(group.answer));
  if (group.close) answer.append(" ", el("span", "badge text-bg-warning", t("Close to the key")));
  left.append(answer, el("div", "small text-body-secondary",
    `${studentsText(group.students.length)}: ${group.students.map((student) => student.name).join("; ")}`));

  const right = el("div", "d-flex align-items-center gap-2");
  const input = pointsInput(question.points, group.points, t("Points for {answer}", { answer: answerText(group.answer) }));
  input.placeholder = t("mixed");
  const full = el("button", "btn btn-sm btn-outline-success text-nowrap", t("Full points"));
  full.type = "button";
  full.addEventListener("click", () => {
    input.value = question.points;
    input.dispatchEvent(new Event("input"));
  });
  input.addEventListener("input", () => {
    const points = pointsValue(input);
    for (const student of group.students) {
      // An empty box leaves each student's own points as they are
      const row = { submission_id: student.submission_id, points: student.points, feedback: null };
      remember(row, points === null ? student.points : points, null);
    }
  });
  right.append(input, el("span", "small text-body-secondary text-nowrap", `/ ${question.points}`), full);
  top.append(left, right);
  item.append(top);
  return item;
}

// One student's short answer: the answer, a points box and a remark.
function shortAnswerRow(row, question) {
  const item = el("div", "list-group-item");
  const top = el("div", "d-flex flex-wrap justify-content-between align-items-center gap-2");
  const name = el("div", "fw-semibold", row.name);
  if (row.points === null) name.append(" ", el("span", "badge text-bg-warning", t("to check")));
  const right = el("div", "d-flex align-items-center gap-2");
  const input = pointsInput(question.points, row.points, t("Points for {name}", { name: row.name }));
  input.placeholder = "?";
  right.append(input, el("span", "small text-body-secondary text-nowrap", `/ ${question.points}`));
  top.append(name, right);

  const remark = el("textarea", "form-control form-control-sm mt-2");
  remark.rows = 1;
  remark.maxLength = 1000;
  remark.value = row.feedback || "";
  remark.placeholder = t("Remark for the student (optional)");
  remark.setAttribute("aria-label", t("Remark for {name}", { name: row.name }));
  const changed = () => remember(row, pointsValue(input), remark.value.trim());
  input.addEventListener("input", changed);
  remark.addEventListener("input", changed);

  item.append(top, el("div", "preserve-lines border rounded p-2 mt-2 small", row.answer), remark);
  item.pointsInput = input; // so a suggestion can fill it in
  return item;
}

function draw() {
  const question = current.question;
  drawQuestion(question);
  document.getElementById("answers-card").classList.remove("d-none");
  const short = question.type === "short_answer";
  document.getElementById("show-scored-box").classList.toggle("d-none", !short);
  document.getElementById("answers-help").textContent = short
    ? t("Type the points for each answer, then press Save scores. Answers not scored yet come first.")
    : t("Answers that did not get full points, the same answers together. Points typed for a group go to every student in it.");

  let items;
  if (short) {
    const rows = current.rows.filter((row) => showScored.checked || row.points === null);
    items = rows.map((row) => shortAnswerRow(row, question));
    document.getElementById("answers-count").textContent = studentsText(rows.length);
  } else {
    items = current.groups.map((group) => groupRow(group, question));
    const students = current.groups.reduce((total, group) => total + group.students.length, 0);
    document.getElementById("answers-count").textContent = studentsText(students);
  }
  document.getElementById("answers-empty").classList.toggle("d-none", items.length > 0);
  document.getElementById("answers-list").replaceChildren(...items);
}

// --- Saving -------------------------------------------------------------------------

async function save() {
  if (changes.size === 0) return true;
  const stopLoading = startLoading(saveButton);
  if (!stopLoading) return false;
  hideError("page-error");
  try {
    const body = { changes: [...changes.values()].map((change) => {
      const item = { submission_id: change.submission_id, points: change.points };
      if (change.feedback !== null) item.feedback = change.feedback; // typed answers have no remark box
      return item;
    }) };
    const response = await apiFetch(`/api/assignments/${assignmentId}/questions/${current.question.id}/points`, {
      method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
    });
    if (!response) return false;
    const data = await response.json();
    if (!response.ok) {
      showError("page-error", data.error || t("Could not save."));
      return false;
    }
    changes = new Map();
    await loadQuestions(current.question.id);
    saveStatus.textContent = t("Saved: {count}", { count: studentsText(data.saved) });
    return true;
  } catch {
    showError("page-error", t("Cannot reach the server. Check your connection."));
    return false;
  } finally {
    stopLoading();
    setSaveState();
  }
}

saveButton.addEventListener("click", save);

// Another question: scores typed for this one are saved first, so nothing is lost.
questionSelect.addEventListener("change", async () => {
  const wanted = questionSelect.value;
  if (current && changes.size > 0) {
    questionSelect.value = current.question.id;
    if (!(await save())) return;
    questionSelect.value = wanted;
  }
  saveStatus.textContent = "";
  await loadAnswers();
});

showScored.addEventListener("change", () => {
  if (changes.size > 0) {
    showScored.checked = !showScored.checked; // drawing again would lose the typed scores
    saveStatus.textContent = t("Save your scores first.");
    return;
  }
  draw();
});

window.addEventListener("beforeunload", (event) => {
  if (changes.size > 0) event.preventDefault();
});

loadQuestions();
