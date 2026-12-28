// Schedule page (admin): the Word files of the timetable, and the details and letterhead they use.
// Uses byId, el, run and data from schedule.js, and problemLine from schedule-import.js.

// The "all" choice, then one per teacher or section. The download link follows the choice.
function wordChoices(selectId, linkId, allText, items) {
  const select = byId(selectId);
  const link = byId(linkId);
  select.replaceChildren(new Option(allText, ""), ...items.map((item) => new Option(item.name, item.id)));
  const address = link.href.split("?")[0];
  const follow = () => { link.href = select.value ? `${address}?id=${select.value}` : address; };
  select.onchange = follow;
  follow();
}

async function loadWordStatus() {
  try {
    const response = await apiFetch("/api/schedule/word");
    if (!response) return;
    const status = await response.json();
    byId("word-details-status").textContent = t("Saved for {count} of {total} teachers.", { count: status.with_details, total: status.teachers });
    byId("word-letterhead-status").textContent = status.letterhead ? t("Uploaded.") : t("Not uploaded yet.");
  } catch {
    showError("schedule-word-error", t("Cannot reach the server. Check your connection."));
  }
}

// uploadWord("details", "Choose the Excel file first.") sends the file of that part, then shows the new status
function uploadWord(part, chooseText) {
  const input = byId(`word-${part}-file`);
  hideError("schedule-word-error");
  byId("schedule-word-problems").classList.add("d-none");
  if (!input.files.length) {
    showError("schedule-word-error", chooseText);
    return;
  }
  run(byId(`word-${part}-button`), async () => {
    const form = new FormData();
    form.append("file", input.files[0]);
    try {
      const response = await apiFetch(`/api/schedule/word/${part}`, { method: "POST", body: form });
      if (!response) return;
      const answer = await response.json();
      if (!response.ok) {
        showError("schedule-word-error", answer.error || t("Something went wrong."));
        return;
      }
      if (answer.errors && answer.errors.length) {
        showError("schedule-word-error", t("Nothing was changed."));
        byId("schedule-word-problems").replaceChildren(...answer.errors.map((problem) => el("li", "", problemLine(problem))));
        byId("schedule-word-problems").classList.remove("d-none");
        return;
      }
      input.value = "";
      await loadWordStatus();
    } catch {
      showError("schedule-word-error", t("Cannot reach the server. Check your connection."));
    }
  });
}

byId("word-details-button").addEventListener("click", () => uploadWord("details", t("Choose the Excel file first.")));
byId("word-letterhead-button").addEventListener("click", () => uploadWord("letterhead", t("Choose the Word file first.")));

byId("schedule-word-modal").addEventListener("show.bs.modal", () => {
  hideError("schedule-word-error");
  byId("schedule-word-problems").classList.add("d-none");
  if (!data) return;
  wordChoices("word-teacher", "word-teacher-link", t("All teachers"), data.teachers);
  wordChoices("word-section", "word-section-link", t("All sections"), data.sections);
  for (const id of ["word-teacher-link", "word-section-link"]) byId(id).classList.toggle("disabled", !data.built);
  if (!data.built) showError("schedule-word-error", t("Build the schedule first"));
  loadWordStatus();
});
