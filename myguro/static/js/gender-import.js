// Students page (admin): set existing students' gender from a class list in Excel. Check file -> what will change,
// and the names that match nobody (skipped), or the problems by row -> Update.
// Uses page and loadUsers() from users.js to refresh the list afterwards.

const genderImportModal = document.getElementById("gender-import-modal");
const genderImportFile = document.getElementById("gender-import-file");
const genderCheckButton = document.getElementById("gender-import-check");
const genderConfirmButton = document.getElementById("gender-import-confirm");

// Shows or hides one part of the popup.
// genderPart("gender-import-problems", true)
function genderPart(id, show) {
  document.getElementById(id).classList.toggle("d-none", !show);
}

// "Male", "Female", or "Not set" for "" (in the person's language).
// genderText("female") -> "Female"
function genderText(gender) {
  return gender === "male" ? t("Male") : gender === "female" ? t("Female") : t("Not set");
}

// One preview row: row number, name, username, grade - section, and "Not set → Female".
function genderRow(change) {
  const row = document.createElement("tr");
  const place = [change.grade, change.section].filter(Boolean).join(" - ");
  for (const value of [change.row, change.name, change.username, place,
    `${genderText(change.was)} → ${genderText(change.gender)}`]) {
    const cell = document.createElement("td");
    cell.textContent = value;
    row.append(cell);
  }
  return row;
}

// Sends the chosen file. dryRun = only check it. Returns the server's answer, or null on an error.
async function sendGenderFile(dryRun) {
  const form = new FormData();
  form.append("file", genderImportFile.files[0]);
  form.append("dry_run", dryRun ? "1" : "0");
  const response = await apiFetch("/api/users/gender-import", { method: "POST", body: form });
  if (!response) return null;
  const data = await response.json();
  if (!response.ok) {
    showError("gender-import-error", data.error || t("Could not read the file."));
    return null;
  }
  return data;
}

function showGenderProblems(errors) {
  document.getElementById("gender-import-problem-list").replaceChildren(...errors.map((problem) => {
    const item = document.createElement("li");
    item.textContent = t("Row {row}: {message}", { row: problem.row, message: problem.message });
    return item;
  }));
  genderPart("gender-import-problems", true);
}

// The names that matched no student, or two students with the same name: skipped, set them by hand.
function showSkipped(data) {
  const skipped = [
    ...data.not_found.map((item) => t("Row {row}: {name} — no student with this name", item)),
    ...data.same_name.map((item) => t("Row {row}: {name} — two or more students have this name", item)),
  ];
  genderPart("gender-import-skipped", skipped.length > 0);
  document.getElementById("gender-import-skipped-text").textContent =
    t("Skipped: {count}. Set their gender by hand (tap the student).", { count: skipped.length });
  document.getElementById("gender-import-skipped-list").replaceChildren(...skipped.map((text) => {
    const item = document.createElement("li");
    item.textContent = text;
    return item;
  }));
}

// What will change (dryRun) or what changed: the summary line, the skipped names and the table.
function showGenderResult(data, done) {
  const count = data.changes.length;
  const result = document.getElementById("gender-import-result");
  result.className = `alert py-2 mb-2 ${done ? "alert-success" : "alert-info"}`;
  const summary = done
    ? t("Gender updated for {students}.", { students: plural(count, "student") })
    : count ? t("{students} will be updated. Check the list, then press Update.", { students: plural(count, "student") })
      : t("Nothing to change.");
  result.textContent = data.unchanged
    ? `${summary} ${t("{count} already have this gender.", { count: data.unchanged })}` : summary;
  showSkipped(data);
  genderPart("gender-import-table", count > 0);
  document.getElementById("gender-import-rows").replaceChildren(...data.changes.map(genderRow));
  genderPart("gender-import-preview", true);
}

genderCheckButton.addEventListener("click", async () => {
  hideError("gender-import-error");
  genderPart("gender-import-problems", false);
  genderPart("gender-import-preview", false);
  genderConfirmButton.classList.add("d-none");
  if (!genderImportFile.files.length) {
    showError("gender-import-error", t("Choose the Excel file first."));
    return;
  }
  const stopLoading = startLoading(genderCheckButton);
  if (!stopLoading) return;
  try {
    const data = await sendGenderFile(true);
    if (!data) return;
    if (data.errors.length) {
      showGenderProblems(data.errors);
      return;
    }
    showGenderResult(data, false);
    if (data.changes.length) {
      genderConfirmButton.textContent = t("Update {students}", { students: plural(data.changes.length, "student") });
      genderConfirmButton.classList.remove("d-none");
    }
  } catch {
    showError("gender-import-error", t("Cannot reach the server. Check your connection."));
  } finally {
    stopLoading();
  }
});

genderConfirmButton.addEventListener("click", async () => {
  hideError("gender-import-error");
  const stopLoading = startLoading(genderConfirmButton);
  if (!stopLoading) return;
  try {
    const data = await sendGenderFile(false);
    if (!data) return;
    genderConfirmButton.classList.add("d-none");
    if (data.errors.length) {
      // Something changed since the check (e.g. a student was renamed meanwhile).
      genderPart("gender-import-preview", false);
      showGenderProblems(data.errors);
      return;
    }
    genderPart("gender-import-choose", false);
    showGenderResult(data, true);
    page = 1; // users.js: show the list from the start
    loadUsers();
  } catch {
    showError("gender-import-error", t("Cannot reach the server. Check your connection."));
  } finally {
    stopLoading();
  }
});

// Each time the popup opens: start again at choosing a file.
genderImportModal.addEventListener("show.bs.modal", () => {
  genderImportFile.value = "";
  hideError("gender-import-error");
  for (const id of ["gender-import-problems", "gender-import-preview"]) genderPart(id, false);
  genderPart("gender-import-choose", true);
  genderConfirmButton.classList.add("d-none");
});

// A new file chosen: hide the old check.
genderImportFile.addEventListener("change", () => {
  genderPart("gender-import-problems", false);
  genderPart("gender-import-preview", false);
  genderConfirmButton.classList.add("d-none");
  hideError("gender-import-error");
});
