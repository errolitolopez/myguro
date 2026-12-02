// System settings (admin): the terms of the school year being looked at. Add, change (Edit fills the form) and
// remove terms. Removing asks first: the work given in it is kept, with no term.

const termList = document.getElementById("term-list");
const termForm = document.getElementById("term-form");
const termName = document.getElementById("term-name");
const termStart = document.getElementById("term-start");
const termEnd = document.getElementById("term-end");
const termSave = document.getElementById("term-save");
const termCancel = document.getElementById("term-cancel");
let editingTerm = null; // the term the form is changing; null = adding a new one

// Back to adding a new term.
function resetTermForm() {
  editingTerm = null;
  termForm.reset();
  termSave.textContent = t("Add");
  termSave.classList.replace("bi-check-lg", "bi-plus-lg");
  termCancel.classList.add("d-none");
}

// One row: name, days, "Now" on the term that has today, and Edit / Delete.
function termItem(term, currentId) {
  const item = document.createElement("li");
  item.className = "list-group-item d-flex flex-wrap justify-content-between align-items-center gap-2";
  const text = document.createElement("div");
  const name = document.createElement("span");
  name.className = "fw-semibold";
  name.textContent = term.name;
  text.append(name);
  if (term.id === currentId) {
    const now = document.createElement("span");
    now.className = "badge text-bg-success ms-2";
    now.textContent = t("Now");
    text.append(now);
  }
  const days = document.createElement("div");
  days.className = "small text-body-secondary";
  days.textContent = termRangeText(term);
  text.append(days);

  const buttons = document.createElement("div");
  buttons.className = "d-flex gap-2";
  const edit = document.createElement("button");
  edit.type = "button";
  edit.className = "btn btn-sm btn-outline-primary bi bi-pencil";
  edit.textContent = ` ${t("Edit")}`;
  edit.addEventListener("click", () => {
    editingTerm = term;
    termName.value = term.name;
    termStart.value = term.start_day;
    termEnd.value = term.end_day;
    termSave.textContent = t("Save");
    termSave.classList.replace("bi-plus-lg", "bi-check-lg");
    termCancel.classList.remove("d-none");
    hideError("term-error");
    termName.focus();
  });
  const remove = document.createElement("button");
  remove.type = "button";
  remove.className = "btn btn-sm btn-outline-danger bi bi-trash";
  remove.setAttribute("aria-label", t("Delete {name}", { name: term.name }));
  // The first tap asks, the second one deletes.
  remove.addEventListener("click", async () => {
    if (!remove.dataset.confirm) {
      remove.dataset.confirm = "1";
      remove.textContent = ` ${t("Tap again to delete")}`;
      return;
    }
    await sendTerm("DELETE", `/api/terms/${term.id}`, null, remove);
  });
  buttons.append(edit, remove);
  item.append(text, buttons);
  return item;
}

function showTerms(data) {
  document.getElementById("terms-year").textContent = document.getElementById("terms-year").dataset.name || "";
  document.getElementById("terms-empty").classList.toggle("d-none", data.terms.length > 0);
  termList.classList.toggle("d-none", data.terms.length === 0);
  termList.replaceChildren(...data.terms.map((term) => termItem(term, data.current_id)));
}

// Sends a change and shows the terms the server sends back. Returns true when it worked.
async function sendTerm(method, url, body, button) {
  hideError("term-error");
  const stopLoading = startLoading(button);
  if (!stopLoading) return false;
  try {
    const response = await apiFetch(url, {
      method,
      headers: { "Content-Type": "application/json" },
      body: body ? JSON.stringify(body) : undefined,
    });
    if (!response) return false;
    const data = await response.json();
    if (!response.ok) {
      showError("term-error", data.error || t("Could not save."));
      return false;
    }
    showTerms(data);
    return true;
  } catch {
    showError("term-error", t("Cannot reach the server. Check your connection."));
    return false;
  } finally {
    stopLoading();
  }
}

termForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const body = { name: termName.value.trim(), start_day: termStart.value, end_day: termEnd.value };
  if (!body.name || !body.start_day || !body.end_day) {
    showError("term-error", t("Type the name and choose the first and last day."));
    return;
  }
  const saved = editingTerm
    ? await sendTerm("PUT", `/api/terms/${editingTerm.id}`, body, termSave)
    : await sendTerm("POST", "/api/terms", body, termSave);
  if (saved) resetTermForm();
});

termCancel.addEventListener("click", () => {
  resetTermForm();
  hideError("term-error");
});

// The year's name for the header badge, then the terms.
(async () => {
  try {
    const years = await apiFetch("/api/school-years");
    if (years && years.ok) {
      const data = await years.json();
      const viewing = data.years.find((year) => year.id === data.viewing_id);
      document.getElementById("terms-year").dataset.name = viewing ? viewing.name : "";
    }
  } catch {
    // The badge is only a label: the terms still load.
  }
  const terms = await loadTerms();
  if (terms) showTerms(terms);
  else showError("term-error", t("Could not load the terms."));
})();
