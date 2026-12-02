// Teacher's learning activity sheets: first the subjects, tap one to open its page with the
// activities of that subject (tap one to edit), and start new ones. The term filter lists the work given in one
// term (it opens on the current term): a sheet shows only its classes of that term, and sheets not given yet are
// always listed (they are in no term yet).

let activities = []; // all of the teacher's sheets; the search filters them here

const list = document.getElementById("activity-list");
const searchInput = document.getElementById("search");
const termFilter = document.getElementById("term-filter");
const modalElement = document.getElementById("new-activity-modal");
const form = document.getElementById("new-activity-form");
const titleInput = document.getElementById("new-title");
const subjectInput = document.getElementById("new-subject");
const createButton = document.getElementById("new-activity-button");
const newSubjectPicker = subjectPicker(subjectInput);

// "2026-10-10 07:17:40" (UTC, from SQLite) -> "Oct 10, 2026" in the viewer's time zone
function formatDate(value) {
  return new Date(value.replace(" ", "T") + "Z").toLocaleDateString(undefined, {
    month: "short", day: "numeric", year: "numeric",
  });
}

const STATUS_LABELS = { not_started: t("not started"), open: t("open"), closed: t("closed") };

// statusBadge("Rizal · open", "open") -> a green badge; closed is dark, not started is grey
function statusBadge(text, status) {
  const badge = document.createElement("span");
  badge.className = `badge ${status === "open" ? "text-bg-success" : status === "closed" ? "text-bg-dark" : "text-bg-secondary"}`;
  badge.textContent = text;
  return badge;
}

// One class or group the sheet is given to: its name and status, and the button that opens, closes or re-opens it
// (the same buttons as in Check results on the activity's page, so a teacher can do it from the list).
function givenRow(given) {
  // Like a table row: the class name takes the space, then the status and the button in columns of the same width
  // on every line (see .given-status and .given-action in glass.css), so they line up down the list.
  const row = document.createElement("div");
  row.className = "d-flex align-items-center gap-2 py-1 border-top";
  const name = document.createElement("div");
  name.className = "small text-truncate";
  name.textContent = given.name;
  name.title = given.name;
  // "30 of 30 submitted" under the name, like the cards on the activity's page
  const counts = document.createElement("div");
  counts.className = "small text-body-secondary";
  counts.textContent = t("{submitted} of {students} submitted", { submitted: given.submitted - given.by_close, students: given.students })
    + byCloseText(given.by_close);
  const label = document.createElement("div");
  label.className = "flex-grow-1 text-truncate";
  label.append(name, counts);
  const action = STATUS_ACTIONS[given.status];
  const button = document.createElement("button");
  button.type = "button";
  button.className = `btn btn-sm text-nowrap given-action bi ${action.icon} ${action.className}`;
  button.textContent = ` ${action.label}`;
  button.setAttribute("aria-label", `${action.label}: ${given.name}`);
  button.addEventListener("click", async () => {
    const stopLoading = startLoading(button);
    if (!stopLoading) return;
    hideError("activities-error");
    try {
      const response = await putStatus(given.assignment_id, action.next, given.name, given.status);
      if (!response) return; // cancelled, or signed out
      if (!response.ok) {
        showError("activities-error", (await response.json()).error || t("Could not save."));
        window.scrollTo({ top: 0 });
        return;
      }
      await loadActivities(); // the badge and the button change together
    } catch {
      showError("activities-error", t("Cannot reach the server. Check your connection."));
    } finally {
      stopLoading();
    }
  });
  const status = statusBadge(STATUS_LABELS[given.status], given.status);
  status.classList.add("given-status");
  row.append(label, status, button);
  return row;
}

// A div, not a link, because it holds buttons: the title and details are the link that opens the sheet.
function activityItem(activity) {
  const row = document.createElement("div");
  row.className = "list-group-item list-group-item-action";

  const link = document.createElement("a");
  link.href = `/activities/${activity.id}`;
  link.className = "d-block text-decoration-none text-reset";
  const title = document.createElement("div");
  title.className = "fw-semibold";
  title.textContent = activity.title;
  const details = document.createElement("div");
  details.className = "small text-body-secondary";
  // Inside a subject the header already says it; a search across every subject still needs it on each row.
  details.textContent = [
    chosenSubject() === null ? activity.subject : "",
    plural(activity.sections, "section"),
    plural(activity.questions, "question"),
    t("edited {date}", { date: formatDate(activity.updated_at) }),
  ].filter(Boolean).join(" · ");
  link.append(title, details);
  row.append(link);

  // Under the details: where the sheet is given, a status and an Open / Close button per class or group, or
  // "Not given yet". Only the school year being viewed is listed.
  const given = document.createElement("div");
  given.className = "mt-2";
  if (activity.given_to.length === 0) {
    given.append(statusBadge(t("Not given yet"), "not_started"));
  } else {
    given.append(...activity.given_to.map(givenRow));
  }
  row.append(given);
  return row;
}

function messageItem(text) {
  const box = document.createElement("div");
  box.className = "list-group";
  const div = document.createElement("div");
  div.className = "list-group-item text-body-secondary";
  div.textContent = text;
  box.append(div);
  return box;
}

// A plain list of activity rows.
function activityListElement(items) {
  const box = document.createElement("div");
  box.className = "list-group";
  box.append(...items.map(activityItem));
  return box;
}

// The chosen term as it goes in a link, so a subject's page keeps it: "&term=3" ("" without terms).
function termQuery() {
  return termFilter.value ? `&term=${encodeURIComponent(termFilter.value)}` : "";
}

// The sheets for the chosen term, each with only the classes or groups given in it. A sheet given only in other
// terms is left out; a sheet not given yet stays.
function activitiesInTerm() {
  const filter = termFilter.value || "all";
  return activities
    .map((activity) => ({ ...activity, given_to: activity.given_to.filter((given) => inTerm(given.term_id, filter)) }))
    .filter((activity, index) => activity.given_to.length > 0 || activities[index].given_to.length === 0);
}

function render() {
  const query = searchInput.value.trim().toLowerCase();
  const subject = chosenSubject(); // null = the list of subjects
  const all = activities;
  const activitiesShown = activitiesInTerm();
  const matches = activitiesShown.filter(
    (activity) => activity.title.toLowerCase().includes(query) || activity.subject.toLowerCase().includes(query),
  );
  if (all.length === 0) {
    list.replaceChildren(messageItem(t("No activities yet. Tap + New activity to write your first one.")));
  } else if (subject !== null) {
    // One subject's page: its activities (the search narrows them)
    const inSubject = matches.filter((activity) => subjectKey(activity.subject) === subject);
    const label = groupBySubject(all).find((group) => group.key === subject)?.label || t("No subject");
    list.replaceChildren(subjectHeaderElement(label, termQuery()),
      inSubject.length ? activityListElement(inSubject)
        : messageItem(query ? t("No activity matches your search.") : t("No activity given in this term.")));
  } else if (query) {
    // Searching on the subjects page lists the matches from every subject
    list.replaceChildren(matches.length ? activityListElement(matches) : messageItem(t("No activity matches your search.")));
  } else if (activitiesShown.length === 0) {
    list.replaceChildren(messageItem(t("No activity given in this term.")));
  } else {
    list.replaceChildren(subjectListElement(groupBySubject(activitiesShown), termQuery()));
  }
}

// --- Deleted sheets ----------------------------------------------------------------------

const deletedToggle = document.getElementById("deleted-toggle");
const deletedList = document.getElementById("deleted-list");
let deletedActivities = [];

// One deleted sheet with a Restore button. A restored sheet comes back with its assignments not started.
function deletedItem(activity) {
  const row = document.createElement("div");
  row.className = "list-group-item d-flex justify-content-between align-items-center gap-2";
  const left = document.createElement("div");
  const title = document.createElement("div");
  title.className = "fw-semibold";
  title.textContent = activity.title;
  const details = document.createElement("div");
  details.className = "small text-body-secondary";
  details.textContent = [activity.subject, t("deleted {date}", { date: formatDate(activity.deleted_at) })].filter(Boolean).join(" · ");
  left.append(title, details);

  const button = document.createElement("button");
  button.type = "button";
  button.className = "btn btn-sm btn-outline-primary text-nowrap bi bi-arrow-counterclockwise";
  button.textContent = t("Restore");
  button.addEventListener("click", async () => {
    const stopLoading = startLoading(button);
    if (!stopLoading) return;
    hideError("activities-error");
    try {
      const response = await apiFetch(`/api/activities/${activity.id}/restore`, { method: "POST" });
      if (!response) return;
      if (!response.ok) {
        showError("activities-error", (await response.json()).error || t("Could not restore the activity."));
        return;
      }
      await loadActivities();
    } catch {
      showError("activities-error", t("Cannot reach the server. Check your connection."));
    } finally {
      stopLoading();
    }
  });
  row.append(left, button);
  return row;
}

function renderDeleted() {
  deletedToggle.classList.toggle("d-none", deletedActivities.length === 0);
  deletedToggle.textContent = t("Deleted ({count})", { count: deletedActivities.length });
  if (deletedActivities.length === 0) deletedList.classList.add("d-none");
  deletedList.replaceChildren(...deletedActivities.map(deletedItem));
}

deletedToggle.addEventListener("click", () => {
  const open = deletedList.classList.toggle("d-none") === false;
  deletedToggle.setAttribute("aria-expanded", String(open));
});

async function loadActivities() {
  try {
    const response = await apiFetch("/api/activities");
    if (!response) return;
    if (!response.ok) {
      showError("activities-error", t("Could not load your activities."));
      return;
    }
    hideError("activities-error");
    activities = (await response.json()).activities;
    render();
    const deleted = await apiFetch("/api/activities?deleted=1");
    if (deleted && deleted.ok) {
      deletedActivities = (await deleted.json()).activities;
      renderDeleted();
    }
  } catch {
    showError("activities-error", t("Cannot reach the server. Check your connection."));
  }
}

searchInput.addEventListener("input", render);
termFilter.addEventListener("change", () => {
  const url = new URL(window.location.href);
  url.searchParams.set("term", termFilter.value);
  history.replaceState(null, "", url.pathname + url.search);
  render();
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  hideError("new-activity-error");
  const title = titleInput.value.trim();
  if (!title) {
    showError("new-activity-error", t("Title is required."));
    titleInput.focus();
    return;
  }
  if (!subjectInput.value.trim()) {
    showError("new-activity-error", t("Subject is required."));
    subjectInput.focus();
    return;
  }

  const stopLoading = startLoading(createButton);
  if (!stopLoading) return;
  try {
    const response = await apiFetch("/api/activities", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title, subject: subjectInput.value.trim() }),
    });
    if (!response) return;
    const data = await response.json();
    if (!response.ok) {
      showError("new-activity-error", data.error || t("Could not create the activity."));
      return;
    }
    window.location.href = `/activities/${data.activity.id}`;
  } catch {
    showError("new-activity-error", t("Cannot reach the server. Check your connection."));
  } finally {
    stopLoading();
  }
});

modalElement.addEventListener("show.bs.modal", () => {
  form.reset();
  newSubjectPicker.sync();
  hideError("new-activity-error");
});
modalElement.addEventListener("shown.bs.modal", () => titleInput.focus());

// The terms first (the filter opens on the term in the address, else the current term, else the whole year).
(async () => {
  const terms = await loadTerms();
  if (terms && terms.terms.length) {
    const fromAddress = new URLSearchParams(window.location.search).get("term");
    fillTermSelect(termFilter, terms.terms, fromAddress || terms.current_id || "all", { withAll: true, withNone: true });
    termFilter.classList.remove("d-none");
  }
  loadActivities();
})();
