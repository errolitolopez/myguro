// Teachers and Students pages (admin only, same page): list the accounts, add new ones,
// rename, reset password, deactivate / activate.

const role = document.querySelector("main").dataset.role; // "teacher", "student" or "supervisor"
const noun = role; // "teacher" / "student", used in messages
// One page at a time; search and filters are done on the server.
let page = 1; // the page shown
let pages = 1; // how many pages the current search has
let loadNumber = 0; // only the newest request updates the list (typing fast sends several)
let editing = null; // the person open in the edit popup
let confirmAction = null; // what t("Yes") does in the confirm box

const list = document.getElementById("user-list");
const searchInput = document.getElementById("search");
// Advanced filter (students page only): full name, grade, section
const sortNameButton = document.getElementById("sort-name");
// The Last login header is there twice (one for phones, one for the wide table): both sort the same way.
const sortLoginButtons = [document.getElementById("sort-login"), document.getElementById("sort-login-wide")];
let sort = "name"; // "name", "name_desc", "login_new" or "login_old" (the server accepts only these)
const gradeFilter = document.getElementById("grade-filter");
const sectionFilter = document.getElementById("section-filter");
const statusFilter = document.getElementById("status-filter");
const recoveryFilter = document.getElementById("recovery-filter");
const genderFilter = document.getElementById("gender-filter");
// The dashboard's "Gender not set" link opens the students page with ?gender=none: start with that filter.
if (genderFilter) {
  const fromLink = new URLSearchParams(window.location.search).get("gender");
  if ([...genderFilter.options].some((option) => option.value === fromLink)) genderFilter.value = fromLink;
}

const addModalElement = document.getElementById("add-user-modal");
const addModal = bootstrap.Modal.getOrCreateInstance(addModalElement);
const addForm = document.getElementById("add-user-form");
const addUsername = document.getElementById("add-username");
const addPassword = document.getElementById("add-password");
const addButton = document.getElementById("add-user-button");

const editModalElement = document.getElementById("edit-user-modal");
const editModal = bootstrap.Modal.getOrCreateInstance(editModalElement);
const editNameButton = document.getElementById("edit-name-button");
const resetButton = document.getElementById("reset-button");
const activeButton = document.getElementById("active-button");
const confirmBox = document.getElementById("confirm-box");
const resetPasswordField = document.getElementById("reset-password-field");
const resetPassword = document.getElementById("reset-password");


// --- List --------------------------------------------------------------------

// One row: name and username on the left, status on the right. Tapping it opens the edit popup.
// textContent is used (not innerHTML) so names can't inject HTML.
function userItem(user) {
  // A div (not a button) so the students page can put a checkbox in it (batch-edit.js).
  const row = document.createElement("div");
  row.tabIndex = 0;
  row.setAttribute("role", "button");
  row.className =
    "list-group-item list-group-item-action rounded-0 d-flex justify-content-between align-items-center gap-2";
  if (!user.active) row.classList.add("text-body-secondary");

  const left = document.createElement("div");
  left.className = "me-auto";
  const name = document.createElement("div");
  name.textContent = user.name;
  // "msantos · 2 classes" (only the username in monospace)
  const details = document.createElement("div");
  details.className = "small text-body-secondary";
  const username = document.createElement("span");
  username.className = "font-monospace";
  username.textContent = user.username;
  const place = gradeSection(user);
  details.append(username, place ? ` · ${place}` : "", ` · ${plural(user.classes, "class", "classes")}`);
  if (user.gender) details.append(` · ${genderLabel(user.gender)}`);
  left.append(name, details);
  // Accounts made before gender was asked for: the admin sets it by editing them (or batch edit on Students).
  if (!user.gender) {
    const missing = document.createElement("span");
    missing.className = "badge rounded-0 text-bg-warning";
    missing.textContent = t("Gender not set");
    left.append(missing);
  }
  // Only logins since the app started recording them have a time; older accounts show a dash.
  // A column of its own on wide screens; on a phone it is a line under the name instead.
  const lastLogin = user.last_login_at ? formatDateTime(user.last_login_at) : "–";
  const phoneLogin = document.createElement("div");
  phoneLogin.className = "small text-body-secondary d-md-none";
  phoneLogin.textContent = `${t("Last login")}: ${lastLogin}`;
  left.append(phoneLogin);
  const loginColumn = document.createElement("div");
  loginColumn.className = "small text-body-secondary d-none d-md-block text-nowrap users-col-login";
  loginColumn.textContent = lastLogin;

  const badge = document.createElement("span");
  if (!user.active) {
    badge.className = "badge rounded-0 text-bg-secondary";
    badge.textContent = t("Deactivated");
  } else if (user.must_change_password) {
    badge.className = "badge rounded-0 text-bg-warning";
    badge.textContent = t("Not logged in yet");
    badge.title = t("Still using the temporary password");
  } else {
    badge.className = "badge rounded-0 text-bg-success";
    badge.textContent = t("Active");
  }

  // Shows the admin who can reset their own password and who must ask for help.
  const recovery = document.createElement("span");
  // rounded-0: square badges in the list
  recovery.className = user.has_recovery_code ? "badge rounded-0 text-bg-info" : "badge rounded-0 text-bg-light border";
  recovery.textContent = user.has_recovery_code ? t("Has recovery code") : t("No recovery code");
  const badges = document.createElement("div");
  badges.className = "d-flex flex-column align-items-end gap-1 users-col-status";
  badges.append(badge, recovery);

  if (typeof selectionBox === "function") row.append(selectionBox(user)); // students page
  row.append(left, loginColumn, badges);
  row.addEventListener("click", () => openEdit(user));
  row.addEventListener("keydown", (event) => {
    if (event.target === row && (event.key === "Enter" || event.key === " ")) {
      event.preventDefault();
      openEdit(user);
    }
  });
  return row;
}

function messageItem(text) {
  const div = document.createElement("div");
  div.className = "list-group-item rounded-0 text-body-secondary";
  div.textContent = text;
  return div;
}

// How many advanced filter fields are filled in (students page).
function filtersInUse() {
  if (!gradeFilter) return 0;
  return [gradeFilter.value !== "*", sectionFilter.value.trim() !== "",
    statusFilter.value !== "", recoveryFilter.value !== "", genderFilter.value !== ""]
    .filter(Boolean).length;
}

function render(data) {
  const inUse = filtersInUse();
  const searching = searchInput.value.trim() !== "" || inUse > 0;
  const filterCount = document.getElementById("filter-count");
  if (filterCount) {
    filterCount.textContent = inUse;
    filterCount.classList.toggle("d-none", inUse === 0);
  }
  if (data.all_count === 0) {
    list.replaceChildren(messageItem(t("No {noun}s yet. Tap + Add {noun} to create an account.", { noun })));
  } else if (data.users.length === 0) {
    list.replaceChildren(messageItem(t("No {noun} matches your search.", { noun })));
  } else {
    list.replaceChildren(...data.users.map(userItem));
  }

  document.getElementById("user-summary").textContent = searching
    ? `${data.total} found`
    : t("{all_count} total · {active_count} active", { all_count: data.all_count, active_count: data.active_count });

  // ‹ Prev · Page 2 of 3 · Next ›
  page = data.page;
  pages = data.pages;
  document.getElementById("pager").classList.toggle("d-none", pages <= 1);
  document.getElementById("page-info").textContent = t("Page {page} of {pages}", { page, pages });
  document.getElementById("prev-page").disabled = page <= 1;
  document.getElementById("next-page").disabled = page >= pages;
  if (typeof selectionShown === "function") selectionShown(data); // students page
}

// Loads the current page of the search from the server.
async function loadUsers() {
  const thisLoad = ++loadNumber;
  const params = new URLSearchParams({ role, page, q: searchInput.value.trim(), sort });
  if (gradeFilter) {
    if (gradeFilter.value !== "*") params.set("grade", gradeFilter.value);
    if (sectionFilter.value.trim()) params.set("section", sectionFilter.value.trim());
    if (statusFilter.value) params.set("status", statusFilter.value);
    if (recoveryFilter.value) params.set("recovery", recoveryFilter.value);
    if (genderFilter.value) params.set("gender", genderFilter.value);
  }
  try {
    const response = await apiFetch(`/api/users?${params}`);
    if (!response || thisLoad !== loadNumber) return; // a newer search is on its way
    if (!response.ok) {
      showError("users-error", t("Could not load the {noun}s.", { noun }));
      return;
    }
    hideError("users-error");
    render(await response.json());
  } catch {
    showError("users-error", t("Cannot reach the server. Check your connection."));
  }
}

function goToPage(newPage) {
  page = newPage;
  loadUsers();
  window.scrollTo({ top: 0 });
}

document.getElementById("prev-page").addEventListener("click", () => goToPage(page - 1));
document.getElementById("next-page").addEventListener("click", () => goToPage(page + 1));

// Search after a short pause in typing, from page 1 again.
let searchTimer = null;
function searchSoon() {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(() => goToPage(1), 250);
}
searchInput.addEventListener("input", searchSoon);
// Header sorting: tap Name for A to Z (the default, active accounts first), again for Z to A. Tap Last login for
// newest first, again for oldest first. The arrow shows the column and direction in use.
function setSort(newSort) {
  sort = newSort;
  const byName = sort === "name" || sort === "name_desc";
  sortNameButton.classList.remove("bi-arrow-up", "bi-arrow-down");
  sortNameButton.classList.add(sort === "name_desc" ? "bi-arrow-down" : "bi-arrow-up");
  sortNameButton.classList.toggle("text-body-secondary", !byName);
  for (const button of sortLoginButtons) {
    button.classList.remove("bi-arrow-down-up", "bi-arrow-down", "bi-arrow-up");
    button.classList.add(byName ? "bi-arrow-down-up" : sort === "login_new" ? "bi-arrow-down" : "bi-arrow-up");
    button.classList.toggle("text-body-secondary", byName);
  }
  goToPage(1);
}
sortNameButton.addEventListener("click", () => setSort(sort === "name" ? "name_desc" : "name"));
for (const button of sortLoginButtons) {
  button.addEventListener("click", () => setSort(sort === "login_new" ? "login_old" : "login_new"));
}
if (gradeFilter) {
  sectionFilter.addEventListener("input", searchSoon);
  gradeFilter.addEventListener("change", () => goToPage(1));
  statusFilter.addEventListener("change", () => goToPage(1));
  recoveryFilter.addEventListener("change", () => goToPage(1));
  genderFilter.addEventListener("change", () => goToPage(1));
  document.getElementById("filter-clear").addEventListener("click", () => {
    sectionFilter.value = "";
    gradeFilter.value = "*";
    statusFilter.value = "";
    recoveryFilter.value = "";
    genderFilter.value = "";
    // Same events the boxes send, so batch-edit.js drops "all matching" too.
    gradeFilter.dispatchEvent(new Event("change"));
  });
}

// --- Add account -------------------------------------------------------------

// { grade, section } from the add or edit form (students only; teachers have none).
function gradeSectionValues(prefix) {
  if (role !== "student") return {};
  return {
    grade: document.getElementById(`${prefix}-grade`).value,
    section: document.getElementById(`${prefix}-section`).value.trim(),
  };
}

// "male" / "female" from the add or edit form's radios, or "" when none is picked.
// genderValue("add") -> "female"
function genderValue(prefix) {
  const picked = document.querySelector(`input[name="${prefix}-gender"]:checked`);
  return picked ? picked.value : "";
}

// genderLabel("male") -> "Male" (in the person's language)
function genderLabel(gender) {
  return gender === "male" ? t("Male") : gender === "female" ? t("Female") : "";
}

// The username is suggested from the name until the admin types their own.
let usernameTyped = false;

// While typing the name, suggest a username (until the admin types their own).
for (const box of ["add-last", "add-first"]) {
  document.getElementById(box).addEventListener("input", () => {
    if (!usernameTyped) {
      const name = personNameValues("add");
      addUsername.value = suggestUsername(name.first_name, name.last_name);
    }
  });
}
addUsername.addEventListener("input", () => {
  usernameTyped = addUsername.value !== "";
});

addForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  hideError("add-user-error");

  const name = personNameValues("add");
  const username = addUsername.value.trim().toLowerCase();
  const password = addPassword.value;
  const nameProblem = personNameProblem(name);
  if (nameProblem) {
    showError("add-user-error", nameProblem);
    document.getElementById(name.last_name ? "add-first" : "add-last").focus();
    return;
  }
  const gender = genderValue("add");
  if (!gender) {
    showError("add-user-error", t("Choose a gender."));
    document.getElementById("add-gender-male").focus();
    return;
  }
  if (!/^[a-z0-9._-]{3,30}$/.test(username)) {
    showError("add-user-error",
      t("Username must be 3 to 30 letters, numbers, dots, dashes or underscores, with no spaces."));
    addUsername.focus();
    return;
  }
  if (password && password.length < 6) {
    showError("add-user-error", t("Password must be at least 6 characters, or leave it empty."));
    addPassword.focus();
    return;
  }

  const stopLoading = startLoading(addButton);
  if (!stopLoading) return;
  try {
    const response = await apiFetch("/api/users", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ role, ...name, gender, username, password, ...gradeSectionValues("add") }),
    });
    if (!response) return;
    const data = await response.json();
    if (!response.ok) {
      showError("add-user-error", data.error || t("Could not create the account."));
      return;
    }
    addModal.hide();
    searchInput.value = "";
    await loadUsers();
    showLoginDetails(data.user, data.temp_password);
  } catch {
    showError("add-user-error", t("Cannot reach the server. Check your connection."));
  } finally {
    stopLoading();
  }
});

// Start each popup with an empty form, and put the cursor in the name field.
addModalElement.addEventListener("show.bs.modal", () => {
  addForm.reset();
  usernameTyped = false;
  hideError("add-user-error");
});
addModalElement.addEventListener("shown.bs.modal", () => document.getElementById("add-last").focus());

// --- Edit account ------------------------------------------------------------

function openEdit(user) {
  editing = user;
  document.getElementById("edit-user-title").textContent = user.name;
  document.getElementById("edit-username").textContent = user.username;
  setPersonName("edit", user);
  // No radio picked for an older account without a gender: Save changes then asks for one.
  for (const radio of document.querySelectorAll('input[name="edit-gender"]')) radio.checked = radio.value === user.gender;
  document.getElementById("edit-gender-missing").classList.toggle("d-none", Boolean(user.gender));
  if (role === "student") {
    const gradeSelect = document.getElementById("edit-grade");
    gradeSelect.querySelectorAll("[data-kept]").forEach((option) => option.remove());
    // A disabled grade is not in the list, but the student keeps it unless it is changed.
    if (user.grade && ![...gradeSelect.options].some((option) => option.value === user.grade)) {
      const kept = new Option(`${user.grade} (disabled)`, user.grade);
      kept.dataset.kept = "1";
      gradeSelect.append(kept);
    }
    gradeSelect.value = user.grade;
    document.getElementById("edit-section").value = user.section;
  }
  activeButton.textContent = user.active ? t("Deactivate") : t("Activate");
  activeButton.className = user.active ? "btn btn-outline-danger" : "btn btn-outline-success";
  resetButton.disabled = !user.active;
  confirmBox.classList.add("d-none");
  hideError("edit-user-error");
  editModal.show();
}

// Sends changes for the person being edited. Returns the server's answer, or null on error.
async function updateUser(changes) {
  hideError("edit-user-error");
  try {
    const response = await apiFetch(`/api/users/${editing.id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(changes),
    });
    if (!response) return null;
    const data = await response.json();
    if (!response.ok) {
      showError("edit-user-error", data.error || t("Could not save."));
      return null;
    }
    await loadUsers();
    return data;
  } catch {
    showError("edit-user-error", t("Cannot reach the server. Check your connection."));
    return null;
  }
}

document.getElementById("edit-name-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const name = personNameValues("edit");
  const nameProblem = personNameProblem(name);
  if (nameProblem) {
    showError("edit-user-error", nameProblem);
    return;
  }
  const gender = genderValue("edit");
  if (!gender) {
    showError("edit-user-error", t("Choose a gender."));
    document.getElementById("edit-gender-male").focus();
    return;
  }
  const stopLoading = startLoading(editNameButton);
  if (!stopLoading) return;
  const data = await updateUser({ ...name, gender, ...gradeSectionValues("edit") });
  stopLoading();
  if (data) editModal.hide();
});

function askConfirm(text, yesLabel, action, withPassword = false) {
  document.getElementById("confirm-text").textContent = text;
  resetPasswordField.classList.toggle("d-none", !withPassword);
  resetPassword.value = "";
  document.getElementById("confirm-yes").textContent = yesLabel;
  confirmAction = action;
  confirmBox.classList.remove("d-none");
}

resetButton.addEventListener("click", () => {
  askConfirm(
    t("Set a new temporary password for {name}? Their current password will stop working.", { name: editing.name }),
    t("Reset password"),
    async () => {
      const data = await updateUser({ reset_password: true, password: resetPassword.value });
      if (!data) return;
      editModal.hide();
      showLoginDetails(data.user, data.temp_password);
    },
    true,
  );
  resetPassword.focus();
});

activeButton.addEventListener("click", () => {
  if (!editing.active) {
    const stopLoading = startLoading(activeButton);
    if (!stopLoading) return;
    updateUser({ active: true }).then((data) => {
      stopLoading();
      if (data) editModal.hide();
    });
    return;
  }
  askConfirm(
    t("Deactivate {name}? They won't be able to log in. ", { name: editing.name }) +
      (role === "teacher" ? t("Their classes and activities are kept.")
        : role === "supervisor" ? t("They can be enabled again later.") : t("Their classes and answers are kept.")),
    t("Deactivate"),
    async () => {
      if (await updateUser({ active: false })) editModal.hide();
    },
  );
});

document.getElementById("confirm-no").addEventListener("click", () => {
  confirmBox.classList.add("d-none");
});
document.getElementById("confirm-yes").addEventListener("click", async (event) => {
  const stopLoading = startLoading(event.currentTarget);
  if (!stopLoading) return;
  await confirmAction();
  stopLoading();
  confirmBox.classList.add("d-none");
});

loadUsers();

// The Role filter: each role has its own list and tools, so the page loads again with that role.
document.getElementById("role-select").addEventListener("change", (event) => {
  window.location.href = `/users?role=${event.target.value}`;
});
