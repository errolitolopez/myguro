// Schedule page (admin): import the filled Excel form. Check file -> what will be imported, or the problems by
// sheet and row -> Import and build. Uses byId, el, run, daysNote, showBuilt, data and load() from schedule.js.

const importFile = byId("schedule-import-file");
const importConfirm = byId("schedule-import-confirm");

// importPart("schedule-import-preview", true) shows one part of the window, false hides it
const importPart = (id, show) => byId(id).classList.toggle("d-none", !show);

// Back to only the chosen file: no problems, no preview, no Import button.
function clearImport() {
  for (const id of ["schedule-import-problems", "schedule-import-warnings", "schedule-import-preview"]) importPart(id, false);
  importConfirm.classList.add("d-none");
  hideError("schedule-import-error");
}

// Sends the chosen file. dryRun = only check it. Returns the server's answer, or null after showing the error.
async function sendImport(dryRun) {
  const form = new FormData();
  form.append("file", importFile.files[0]);
  form.append("dry_run", dryRun ? "1" : "0");
  try {
    const response = await apiFetch("/api/schedule/import", { method: "POST", body: form });
    if (!response) return null;
    const answer = await response.json();
    if (response.ok) return answer;
    showError("schedule-import-error", answer.error || t("Something went wrong."));
  } catch {
    showError("schedule-import-error", t("Cannot reach the server. Check your connection."));
  }
  return null;
}

// problemLine({sheet: "2. Sections", row: 5, message: "..."}) -> "2. Sections, row 5: ..."
function problemLine(problem) {
  return problem.row === null ? `${problem.sheet}: ${problem.message}`
    : t("{sheet}, row {row}: {message}", problem);
}

function showLines(partId, listId, lines) {
  byId(listId).replaceChildren(...lines.map((line) => el("li", "", line)));
  importPart(partId, lines.length > 0);
}

// One preview row: the section, "PHILO 5 · LOMOTAN" for each subject with its days, and the total.
function importRow(section, dayNames) {
  const row = el("tr");
  const subjects = el("td");
  subjects.append(...section.subjects.map((item) => {
    const line = el("div", "", `${item.subject} ${item.per_week} · ${item.teacher}`);
    if (item.per_day) line.append(el("span", "text-body-secondary small", ` (${t("{count} a day", { count: item.per_day })})`));
    if (item.periods.length) {
      const periods = item.periods.map((period) => period + 1).join(", ");
      line.append(el("span", "text-body-secondary small", ` (${t("Only in periods {periods}", { periods })})`));
    }
    if (item.days.length) line.append(el("span", "text-body-secondary small", ` (${daysNote(item, dayNames)})`));
    return line;
  }));
  row.append(el("td", "fw-semibold", section.name), subjects, el("td", "text-end", String(section.periods)));
  return row;
}

function showImport(answer) {
  const warnings = answer.warnings.map(problemLine);
  if (answer.summary && answer.summary.not_linked.length) {
    warnings.push(t("No MyGuro account linked, so they can not see their schedule yet: {names}",
      { names: answer.summary.not_linked.join(", ") }));
  }
  showLines("schedule-import-problems", "schedule-import-problem-list", answer.errors.map(problemLine));
  showLines("schedule-import-warnings", "schedule-import-warning-list", warnings);
  importPart("schedule-import-preview", Boolean(answer.summary));
  importConfirm.classList.toggle("d-none", !answer.summary);
  if (!answer.summary) return;
  byId("schedule-import-result").textContent = t("Ready to import: {sections}, {teachers}, {periods} a week.", {
    sections: plural(answer.summary.sections.length, "section"), teachers: plural(answer.summary.teachers, "teacher"),
    periods: plural(answer.summary.periods, "period") });
  byId("schedule-import-hours").textContent = t("Days: {days}. Class hours: {hours}.",
    { days: answer.summary.days.map((day) => day.slice(0, 3)).join(", "), hours: answer.summary.hours.join(", ") });
  byId("schedule-import-rows").replaceChildren(...answer.summary.sections.map((section) => importRow(section, answer.summary.days)));
}

byId("schedule-import-check").addEventListener("click", () => {
  clearImport();
  if (!importFile.files.length) {
    showError("schedule-import-error", t("Choose the Excel file first."));
    return;
  }
  run(byId("schedule-import-check"), async () => {
    const answer = await sendImport(true);
    if (answer) showImport(answer);
  });
});

importConfirm.addEventListener("click", () => {
  const replaces = data && (data.sections.length || data.teachers.length);
  if (replaces && !window.confirm(t("Replace all the sections, teachers, subjects and the timetable on this page?"))) return;
  run(importConfirm, async () => {
    const answer = await sendImport(false);
    if (!answer) return;
    if (!answer.built) { // the file or the accounts changed since the check
      showImport(answer);
      return;
    }
    bootstrap.Modal.getOrCreateInstance(byId("schedule-import-modal")).hide();
    await load();
    showBuilt(answer.built);
  });
});

// Each time the window opens: start again at choosing a file. A new file hides the old check.
byId("schedule-import-modal").addEventListener("show.bs.modal", () => {
  importFile.value = "";
  clearImport();
});
importFile.addEventListener("change", clearImport);
