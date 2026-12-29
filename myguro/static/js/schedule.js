// Schedule generator (admin): enter the sections, teachers and subjects, set the rules, build the
// timetable, swap two periods by hand, then publish it to the teachers.

let data = null; // from /api/schedule
let editingSection = null; // the section open in the form, or null when adding
let editingTeacher = null;
let picked = null; // the first period tapped for a swap: {day, period}

const byId = (id) => document.getElementById(id);

function el(tag, className = "", text = "") {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== "") element.textContent = text;
  return element;
}

// send("/api/schedule/sections", "POST", {...}, "section-form-error") -> the answer as an object, or null
// after showing the problem in the error box.
async function send(url, method, body, errorId) {
  try {
    const response = await apiFetch(url, {
      method,
      headers: { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    if (!response) return null;
    const answer = await response.json();
    if (!response.ok) {
      showError(errorId, answer.error || t("Something went wrong."));
      return null;
    }
    hideError(errorId);
    return answer;
  } catch {
    showError(errorId, t("Cannot reach the server. Check your connection."));
    return null;
  }
}

// run(button, task) disables the button with a spinner while the task runs
async function run(button, task) {
  const stop = startLoading(button);
  if (!stop) return;
  try {
    await task();
  } finally {
    stop();
  }
}

const teacherName = (id) => (data.teachers.find((teacher) => teacher.id === id) || {}).name || "";
const periodsOf = (sectionId) => data.assignments.filter((a) => a.section_id === sectionId)
  .reduce((sum, a) => sum + a.per_week, 0);
const SLOTS_A_WEEK = () => data.days.length * data.periods.length;

// --- loading and the top of the page -----------------------------------------------------

async function load() {
  try {
    const response = await apiFetch("/api/schedule");
    if (!response) return;
    if (!response.ok) {
      showError("schedule-error", t("Could not load the schedule."));
      return;
    }
    hideError("schedule-error");
    data = await response.json();
    renderAll();
  } catch {
    showError("schedule-error", t("Cannot reach the server. Check your connection."));
  }
}

function renderAll() {
  const state = !data.built ? "not built yet" : data.published ? "published to teachers" : "built, not published";
  byId("schedule-status").textContent =
    `${plural(data.sections.length, "section")} · ${plural(data.teachers.length, "teacher")} · ${state}`;
  byId("publish-button").disabled = !data.built;
  byId("trade-button").disabled = !data.built;
  byId("publish-button").lastChild.textContent = data.published ? t("Take back from teachers") : t("Publish to teachers");
  if (data.problems.length) showResult(t("The timetable breaks these rules:"), data.problems);
  renderSections();
  renderTeachers();
  renderAssignmentSection();
  renderAssignments();
  byId("rule-gap").value = data.rules.max_gap;
  byId("rule-no-gaps").checked = data.rules.no_student_gaps;
  byId("rule-day").value = data.rules.max_per_day === null ? "" : data.rules.max_per_day;
  renderViewSelect();
}

// showResult("Built", ["line", ...]) puts a message with an optional list in the blue box
function showResult(title, lines = []) {
  const box = byId("schedule-result");
  const list = el("ul", "mb-0");
  list.append(...lines.map((line) => el("li", "", line)));
  box.replaceChildren(el("div", lines.length ? "fw-semibold" : "", title), ...(lines.length ? [list] : []));
  box.classList.remove("d-none");
}

function emptyRow(text) {
  return el("div", "list-group-item text-body-secondary", text);
}

// --- subjects, in the lists and in the windows of a section and a teacher -----------------------

// hoursText(5) -> "4 h 10 min": how long that many periods take
function hoursText(periods) {
  const minutes = periods * data.period_minutes;
  return t("{hours} h {minutes} min", { hours: Math.floor(minutes / 60), minutes: minutes % 60 });
}

// The right side of a section's or teacher's row: "24 / 30 periods" and the hours, red when it is too many
function loadBadge(load, room) {
  const right = el("div", "text-end flex-shrink-0");
  right.append(el("span", `badge ${load > room ? "text-bg-danger" : "text-bg-secondary"}`, t("{load} / {room} periods", { load, room })),
    el("div", "small text-body-secondary", hoursText(load)));
  right.append(el("div", "small text-body-secondary bi bi-pencil", ` ${t("Edit")}`));
  if (load > room) right.append(el("div", "small text-danger", t("Too many")));
  return right;
}

// The subject rows of a window, "section" or "teacher". In a section's window a row chooses the teacher, in a teacher's
// window the section. They are saved together with the section or teacher.
const LOAD_CHOICES = {
  section: { field: "teacher_id", name: () => t("Teacher"), items: () => data.teachers, room: () => SLOTS_A_WEEK() },
  teacher: { field: "section_id", name: () => t("Section"), items: () => data.sections,
    room: () => SLOTS_A_WEEK() - byId("blocked-table").querySelectorAll("input:checked").length },
};

function loadRow(kind, assignment) {
  const choice = LOAD_CHOICES[kind];
  const row = el("div", "row gx-2 mb-2 align-items-center");
  const subject = el("input", "form-control form-control-sm");
  subject.maxLength = 30;
  subject.setAttribute("aria-label", t("Subject"));
  subject.setAttribute("list", "load-subjects");
  subject.dataset.field = "subject";
  const other = el("select", "form-select form-select-sm");
  other.setAttribute("aria-label", choice.name());
  other.append(new Option(choice.name(), ""), ...choice.items().map((item) => new Option(item.name, item.id)));
  other.dataset.field = "other";
  const perWeek = el("input", "form-control form-control-sm");
  perWeek.type = "number";
  perWeek.min = 1;
  perWeek.max = SLOTS_A_WEEK();
  perWeek.setAttribute("aria-label", t("Periods a week"));
  perWeek.dataset.field = "week";
  if (assignment) {
    subject.value = assignment.subject;
    subject.title = assignment.subject; // a long name can be cut off
    other.value = String(assignment[choice.field]);
    perWeek.value = assignment.per_week;
    // A section and its subject are what a saved row is found by: remove it and add another to change those
    subject.disabled = true;
    other.disabled = kind === "teacher";
  }
  const remove = el("button", "btn btn-sm btn-outline-danger bi bi-trash");
  remove.type = "button";
  remove.setAttribute("aria-label", assignment ? t("Remove {subject}", { subject: assignment.subject }) : t("Delete"));
  remove.addEventListener("click", () => {
    row.remove();
    showLoadTotal(kind);
  });
  [[subject, "col-5"], [other, "col"], [perWeek, "col-2"], [remove, "col-auto"]].forEach(([field, width]) => {
    const cell = el("div", width);
    cell.append(field);
    row.append(cell);
  });
  return row;
}

// The rows as the server takes them; a row left empty is skipped
function readLoads(kind) {
  return [...byId(`${kind}-load-list`).children].map((row) => {
    const field = (name) => row.querySelector(`[data-field="${name}"]`).value.trim();
    return { subject: field("subject").toUpperCase(), [LOAD_CHOICES[kind].field]: Number(field("other")) || null,
      per_week: Number(field("week")) || null };
  }).filter((load) => load.subject || load[LOAD_CHOICES[kind].field] || load.per_week);
}

// "24 / 30 periods · 20 h 0 min" while typing, red when it is too many
function showLoadTotal(kind) {
  const load = readLoads(kind).reduce((sum, item) => sum + (item.per_week || 0), 0);
  const room = LOAD_CHOICES[kind].room();
  const total = byId(`${kind}-load-total`);
  total.className = `small ${load > room ? "text-danger fw-semibold" : "text-body-secondary"}`;
  total.textContent = [t("{load} / {room} periods", { load, room }), hoursText(load), load > room ? t("Too many") : ""].filter(Boolean).join(" · ");
}

// Fills the subject rows of a window with these assignments, and closes its "More options"
function openLoads(kind, assignments) {
  const sorted = [...assignments].sort((a, b) => a.subject.localeCompare(b.subject));
  byId(`${kind}-load-list`).replaceChildren(...sorted.map((assignment) => loadRow(kind, assignment)));
  byId("load-subjects").replaceChildren(...[...new Set(data.assignments.map((a) => a.subject))].sort().map((name) => new Option(name)));
  bootstrap.Collapse.getOrCreateInstance(byId(`${kind}-more`), { toggle: false }).hide();
  showLoadTotal(kind);
}

Object.keys(LOAD_CHOICES).forEach((kind) => {
  byId(`${kind}-load-add`).addEventListener("click", () => {
    const row = loadRow(kind, null);
    byId(`${kind}-load-list`).append(row);
    row.querySelector("input").focus();
  });
  byId(`${kind}-load-list`).addEventListener("input", () => showLoadTotal(kind));
});
byId("blocked-table").addEventListener("change", () => showLoadTotal("teacher"));

// --- sections ----------------------------------------------------------------------------

// One line for each subject of the section: "PEH: ERILIS · 2 periods, 1 h 40 min a week"
function sectionSubjects(section) {
  return data.assignments.filter((a) => a.section_id === section.id).map((a) => {
    const line = el("div", "small text-body-secondary mt-1");
    line.append(el("span", "text-body", `${a.subject}: `), teacherName(a.teacher_id),
      ` · ${t("{periods} periods, {hours} a week", { periods: a.per_week, hours: hoursText(a.per_week) })}`);
    return line;
  });
}

function renderSections() {
  if (!data.sections.length) {
    byId("section-list").replaceChildren(emptyRow(t("No sections yet. Tap Add section.")));
    return;
  }
  byId("section-list").replaceChildren(...data.sections.map((section) => {
    const row = el("button", "list-group-item list-group-item-action d-flex justify-content-between align-items-start gap-2 py-3");
    row.type = "button";
    const left = el("div");
    left.append(el("div", "fs-5 fw-bold text-primary-emphasis lh-sm", section.name),
      el("div", "small text-body-secondary", [section.grade && t("Grade {grade}", { grade: section.grade }), section.strand, section.room && t("Room {room}", { room: section.room }),
        section.adviser].filter(Boolean).join(" · ")));
    left.append(...sectionSubjects(section));
    row.append(left, loadBadge(periodsOf(section.id), SLOTS_A_WEEK()));
    row.addEventListener("click", () => openSectionForm(section));
    return row;
  }));
}

const sectionModal = () => bootstrap.Modal.getOrCreateInstance(byId("section-modal"));

function openSectionForm(section) {
  editingSection = section;
  byId("section-modal-title").textContent = section ? t("Edit section") : t("Add section");
  byId("section-name").value = section ? section.name : "";
  byId("section-grade").value = section ? section.grade : "";
  byId("section-room").value = section ? section.room : "";
  byId("section-adviser").value = section ? section.adviser : "";
  openLoads("section", section ? data.assignments.filter((a) => a.section_id === section.id) : []);
  byId("section-delete").classList.toggle("d-none", !section);
  hideError("section-form-error");
  sectionModal().show();
}

byId("add-section-button").addEventListener("click", () => openSectionForm(null));
byId("section-modal").addEventListener("shown.bs.modal", () => byId("section-name").focus());

byId("section-form").addEventListener("submit", (event) => {
  event.preventDefault();
  run(byId("section-save"), async () => {
    const body = { name: byId("section-name").value, grade: byId("section-grade").value,
      room: byId("section-room").value, adviser: byId("section-adviser").value, loads: readLoads("section") };
    const url = editingSection ? `/api/schedule/sections/${editingSection.id}` : "/api/schedule/sections";
    if (!await send(url, editingSection ? "PUT" : "POST", body, "section-form-error")) return;
    sectionModal().hide();
    await load();
    if (data.built) showResult(t("Saved. Build the schedule again to use it."), data.problems);
  });
});

byId("section-delete").addEventListener("click", () => {
  if (!window.confirm(t("Delete this section and its subjects and timetable?"))) return;
  run(byId("section-delete"), async () => {
    if (!await send(`/api/schedule/sections/${editingSection.id}`, "DELETE", undefined, "section-form-error")) return;
    sectionModal().hide();
    await load();
  });
});

// --- teachers ----------------------------------------------------------------------------

// One line for each subject the teacher has: "PEH: 12-HOPE (2), 12-CHARITY (5) · 7 periods, 5 h 50 min a week"
function teacherSubjects(teacher) {
  const subjects = new Map(); // subject -> its assignments, one per section
  data.assignments.filter((a) => a.teacher_id === teacher.id).forEach((a) => {
    subjects.set(a.subject, [...(subjects.get(a.subject) || []), a]);
  });
  const nameOf = (id) => (data.sections.find((section) => section.id === id) || {}).name || "";
  return [...subjects].map(([subject, items]) => {
    const line = el("div", "small text-body-secondary mt-1");
    const total = items.reduce((sum, a) => sum + a.per_week, 0);
    line.append(el("span", "text-body", `${subject}: `),
      items.map((a) => `${nameOf(a.section_id)} (${a.per_week})`).sort().join(", "),
      ` · ${t("{periods} periods, {hours} a week", { periods: total, hours: hoursText(total) })}`);
    return line;
  });
}

function renderTeachers() {
  if (!data.teachers.length) {
    byId("teacher-list").replaceChildren(emptyRow(t("No teachers yet. Tap Add teacher.")));
    return;
  }
  byId("teacher-list").replaceChildren(...data.teachers.map((teacher) => {
    const row = el("button", "list-group-item list-group-item-action d-flex justify-content-between align-items-start gap-2 py-3");
    row.type = "button";
    const account = data.accounts.find((item) => item.id === teacher.user_id);
    const left = el("div");
    // The name is the only big, bold and colored text of the row, so the eye finds it first
    left.append(el("div", "fs-5 fw-bold text-primary-emphasis lh-sm", teacher.name),
      el("div", "small text-body-secondary", [account ? t("Account {username}", { username: account.username }) : t("No account linked"),
        teacher.blocked.length ? `${plural(teacher.blocked.length, "period")} unavailable` : ""].filter(Boolean).join(" · ")));
    const load = data.assignments.filter((a) => a.teacher_id === teacher.id).reduce((sum, a) => sum + a.per_week, 0);
    left.append(...teacherSubjects(teacher));
    // The most they can teach: every period of the week without the ones they can not
    const room = SLOTS_A_WEEK() - teacher.blocked.length;
    row.append(left, loadBadge(load, room));
    row.addEventListener("click", () => openTeacherForm(teacher));
    return row;
  }));
}

const teacherModal = () => bootstrap.Modal.getOrCreateInstance(byId("teacher-modal"));

function openTeacherForm(teacher) {
  editingTeacher = teacher;
  byId("teacher-modal-title").textContent = teacher ? t("Edit teacher") : t("Add teacher");
  byId("teacher-name").value = teacher ? teacher.name : "";
  byId("teacher-gap").value = teacher && teacher.max_gap !== null ? teacher.max_gap : "";
  byId("teacher-day").value = teacher && teacher.max_per_day !== null ? teacher.max_per_day : "";

  // The accounts not linked to another teacher
  const taken = new Set(data.teachers.filter((item) => !teacher || item.id !== teacher.id).map((item) => item.user_id));
  const select = byId("teacher-account");
  select.replaceChildren(new Option(t("No account"), ""),
    ...data.accounts.filter((account) => !taken.has(account.id)).map((account) => new Option(`${account.name} (${account.username})`, account.id)));
  select.value = teacher && teacher.user_id ? String(teacher.user_id) : "";

  // A box for every day and period the teacher might not be free
  const blocked = new Set((teacher ? teacher.blocked : []).map(([day, period]) => `${day}-${period}`));
  const head = el("tr");
  head.append(el("th", "", ""), ...data.days.map((day) => el("th", "small", day.slice(0, 3))));
  const rows = data.periods.map((period, index) => {
    const row = el("tr");
    row.append(el("th", "small text-nowrap fw-normal", period.label));
    data.days.forEach((_, day) => {
      const cell = el("td");
      const box = el("input", "form-check-input");
      box.type = "checkbox";
      box.dataset.day = day;
      box.dataset.period = index;
      box.checked = blocked.has(`${day}-${index}`);
      box.setAttribute("aria-label", `${data.days[day]} ${period.label} unavailable`);
      cell.append(box);
      row.append(cell);
    });
    return row;
  });
  byId("blocked-table").replaceChildren(head, ...rows);

  openLoads("teacher", teacher ? data.assignments.filter((a) => a.teacher_id === teacher.id) : []);

  byId("teacher-delete").classList.toggle("d-none", !teacher);
  hideError("teacher-form-error");
  teacherModal().show();
}

byId("add-teacher-button").addEventListener("click", () => openTeacherForm(null));
byId("teacher-modal").addEventListener("shown.bs.modal", () => byId("teacher-name").focus());

byId("teacher-form").addEventListener("submit", (event) => {
  event.preventDefault();
  // A subject that another teacher has now moves to this one, but only after a yes
  const loads = readLoads("teacher");
  const taken = loads.map((load) => data.assignments.find((a) => a.section_id === load.section_id && a.subject === load.subject
    && (!editingTeacher || a.teacher_id !== editingTeacher.id))).filter(Boolean);
  if (taken.length) {
    const names = taken.map((a) => `${(data.sections.find((s) => s.id === a.section_id) || {}).name} ${a.subject} (${teacherName(a.teacher_id)})`);
    if (!window.confirm(t("Another teacher has these now: {list}. Move them to this teacher?", { list: names.join(", ") }))) return;
    loads.forEach((load) => { load.take = true; });
  }
  run(byId("teacher-save"), async () => {
    const number = (id) => (byId(id).value === "" ? null : Number(byId(id).value));
    const body = {
      name: byId("teacher-name").value,
      user_id: number("teacher-account"),
      max_gap: number("teacher-gap"),
      max_per_day: number("teacher-day"),
      blocked: [...byId("blocked-table").querySelectorAll("input:checked")].map((box) => [Number(box.dataset.day), Number(box.dataset.period)]),
      loads,
    };
    const url = editingTeacher ? `/api/schedule/teachers/${editingTeacher.id}` : "/api/schedule/teachers";
    if (!await send(url, editingTeacher ? "PUT" : "POST", body, "teacher-form-error")) return;
    teacherModal().hide();
    await load();
    if (data.built) showResult(t("Saved. Build the schedule again to use it."), data.problems);
  });
});

byId("teacher-delete").addEventListener("click", () => {
  if (!window.confirm(t("Delete this teacher?"))) return;
  run(byId("teacher-delete"), async () => {
    if (!await send(`/api/schedule/teachers/${editingTeacher.id}`, "DELETE", undefined, "teacher-form-error")) return;
    teacherModal().hide();
    await load();
  });
});

// --- subjects of a section ---------------------------------------------------------------

const chosenSection = () => Number(byId("assignment-section").value) || null;

function renderAssignmentSection() {
  const select = byId("assignment-section");
  const keep = select.value;
  select.replaceChildren(...data.sections.map((section) => new Option(section.name, section.id)));
  if (data.sections.some((section) => String(section.id) === keep)) select.value = keep;
}

// checkMenu("Days", ["Monday", ...], [0], label) -> {element, menu, chosen, refresh}: a button that opens a list
// of checkboxes. The button shows label(chosen numbers), chosen is the Set of ticked numbers.
let menuCount = 0; // a different id for every checkbox
function checkMenu(name, items, ticked, label) {
  const chosen = new Set(ticked);
  const element = el("div", "dropdown");
  const button = el("button", "btn btn-sm btn-outline-secondary dropdown-toggle w-100 text-truncate");
  button.type = "button";
  button.dataset.bsToggle = "dropdown";
  button.dataset.bsAutoClose = "outside"; // stays open while ticking
  button.setAttribute("aria-expanded", "false");
  const refresh = () => {
    button.textContent = label([...chosen].sort());
    button.setAttribute("aria-label", `${name}: ${button.textContent}`);
  };
  const menu = el("div", "dropdown-menu px-3");
  items.forEach((text, number) => menu.append(menuCheck(text, chosen.has(number), (on) => {
    if (on) chosen.add(number);
    else chosen.delete(number);
    refresh();
  })));
  refresh();
  element.append(button, menu);
  return { element, menu, chosen, refresh };
}

function menuCheck(text, checked, change) {
  const line = el("div", "form-check text-nowrap");
  const box = el("input", "form-check-input");
  box.type = "checkbox";
  box.id = `menu-check-${menuCount += 1}`;
  box.checked = checked;
  box.addEventListener("change", () => change(box.checked));
  const label = el("label", "form-check-label", text);
  label.htmlFor = box.id;
  line.append(box, label);
  return line;
}

// The columns of a subject's row: [heading, width on a phone, width on one line]
const SUBJECT_COLUMNS = () => [
  [t("Subject"), "col-12", "col-lg-3"], [t("Teacher"), "col-12", "col-lg-2"], [t("A week"), "col-6", "col-lg-1"],
  [t("A day"), "col-6", "col-lg-1"], [t("Days"), "col-6", "col-lg-2"], [t("Periods"), "col-6", "col-lg-2"]];

// The headings, only when the row is on one line; on a phone each field has its own label
function assignmentHead() {
  const row = el("div", "row g-2 mb-1 small text-body-secondary d-none d-lg-flex");
  row.append(...SUBJECT_COLUMNS().map(([name, , wide]) => el("div", wide, name)));
  return row;
}

// One editable row: subject, teacher, periods a week, sessions a day, days, periods, Save (and Delete for a saved one)
function assignmentRow(assignment) {
  const row = el("div", "row g-2 align-items-end mb-2");
  const subject = el("input", "form-control form-control-sm");
  subject.maxLength = 30;
  subject.placeholder = t("Subject");
  subject.setAttribute("aria-label", t("Subject"));
  subject.value = assignment ? assignment.subject : "";
  subject.title = subject.value; // a long name can be cut off
  subject.disabled = Boolean(assignment); // the subject is the key; delete it to rename
  const teacher = el("select", "form-select form-select-sm");
  teacher.setAttribute("aria-label", t("Teacher"));
  teacher.append(new Option(t("Teacher"), ""), ...data.teachers.map((item) => new Option(item.name, item.id)));
  teacher.value = assignment ? String(assignment.teacher_id) : "";
  const perWeek = el("input", "form-control form-control-sm");
  perWeek.type = "number";
  perWeek.min = 1;
  perWeek.max = SLOTS_A_WEEK();
  perWeek.setAttribute("aria-label", t("Periods a week"));
  perWeek.value = assignment ? assignment.per_week : "";
  const perDay = el("select", "form-select form-select-sm");
  perDay.setAttribute("aria-label", t("Sessions a day"));
  perDay.append(new Option(t("Any"), ""), ...data.periods.map((_, index) => new Option(index + 1, index + 1)));
  perDay.value = assignment && assignment.per_day ? String(assignment.per_day) : "";

  let daysFirst = Boolean(assignment) && !assignment.days_must; // the days are only filled first, others are allowed
  const days = checkMenu(t("Days"), data.days, assignment ? assignment.days : [], (chosen) => {
    if (!chosen.length) return t("Any day");
    const names = chosen.map((day) => data.days[day].slice(0, 3)).join(", ");
    return daysFirst ? t("{days} first", { days: names }) : names;
  });
  days.menu.append(el("hr", "my-2"), menuCheck(t("Other days too, if needed"), daysFirst, (on) => {
    daysFirst = on;
    days.refresh();
  }));
  const periods = checkMenu(t("Periods"), data.periods.map((period, index) => `${index + 1} · ${period.label}`),
    assignment ? assignment.periods : [],
    (chosen) => (chosen.length ? chosen.map((period) => period + 1).join(", ") : t("Any period")));

  const save = el("button", `btn btn-sm btn-outline-success bi ${assignment ? "bi-check-lg" : "bi-plus-lg"}`);
  save.type = "button";
  save.title = assignment ? t("Save") : t("Add");
  save.setAttribute("aria-label", assignment ? `${t("Save")}: ${assignment.subject}` : t("Add"));
  // The problem is shown under this row: the page's own error box is at the top, out of sight from here
  const error = el("div", "alert alert-danger py-2 mb-0 d-none");
  error.id = `assignment-error-${assignment ? assignment.id : "new"}`;
  error.setAttribute("role", "alert");
  row.addEventListener("input", () => { row.dataset.unsaved = "1"; });
  save.addEventListener("click", () => run(save, async () => {
    const body = { section_id: chosenSection(), subject: subject.value, teacher_id: Number(teacher.value) || null,
      per_week: perWeek.value === "" ? null : Number(perWeek.value), per_day: Number(perDay.value) || null,
      days: [...days.chosen], days_must: !daysFirst, periods: [...periods.chosen] };
    if (!await send("/api/schedule/assignments", "PUT", body, error.id)) return;
    await load();
    if (data.built) showResult(t("Saved. Build the schedule again to use it."), data.problems);
  }));

  const fields = [subject, teacher, perWeek, perDay, days.element, periods.element];
  SUBJECT_COLUMNS().forEach(([name, narrow, wide], index) => {
    const cell = el("div", `${narrow} ${wide}`);
    cell.append(el("div", "small text-body-secondary d-lg-none", name), fields[index]);
    row.append(cell);
  });
  const actions = el("div", "col-12 col-lg-1 d-flex gap-1");
  actions.append(save);
  if (assignment) {
    const remove = el("button", "btn btn-sm btn-outline-danger bi bi-trash");
    remove.type = "button";
    remove.setAttribute("aria-label", t("Remove {subject}", { subject: assignment.subject }));
    remove.addEventListener("click", () => run(remove, async () => {
      if (!await send(`/api/schedule/assignments/${assignment.id}`, "DELETE", undefined, "schedule-error")) return;
      await load();
    }));
    actions.append(remove);
  }
  const problem = el("div", "col-12");
  problem.append(error);
  row.append(actions, problem);
  return row;
}

// daysNote({days: [0, 1, 2], days_must: true}) -> "Only on Mon, Tue, Wed" (in the import's preview)
function daysNote(assignment) {
  const days = assignment.days.map((day) => data.days[day].slice(0, 3)).join(", ");
  return assignment.days_must ? t("Only on {days}", { days }) : t("On {days} first, then the other days", { days });
}

function renderAssignments() {
  const sectionId = chosenSection();
  if (!sectionId) {
    byId("assignment-list").replaceChildren(el("div", "text-body-secondary", t("Add a section first.")));
    return;
  }
  const mine = data.assignments.filter((assignment) => assignment.section_id === sectionId);
  const total = periodsOf(sectionId);
  const note = el("div", `small mb-2 ${total > SLOTS_A_WEEK() ? "text-danger" : "text-body-secondary"}`,
    `${total} of ${SLOTS_A_WEEK()} periods a week used`);
  const help = el("div", "small text-body-secondary mb-2",
    t("A week and a day are numbers of periods: 2 a week with 2 a day puts both on one day."));
  byId("assignment-list").replaceChildren(note, help, assignmentHead(), ...mine.map(assignmentRow), assignmentRow(null));
}

byId("assignment-section").addEventListener("change", renderAssignments);

// --- rules, building, publishing -----------------------------------------------------------

byId("rules-form").addEventListener("submit", (event) => {
  event.preventDefault();
  run(byId("rules-button"), async () => {
    const day = byId("rule-day").value;
    const answer = await send("/api/schedule/rules", "PUT",
      { max_gap: byId("rule-gap").value === "" ? null : Number(byId("rule-gap").value), max_per_day: day === "" ? null : Number(day),
        no_student_gaps: byId("rule-no-gaps").checked },
      "schedule-error");
    if (answer) showResult(t("Rules saved. Build the schedule again to use them."));
  });
});

byId("generate-button").addEventListener("click", () => {
  if (byId("assignment-list").querySelector("[data-unsaved]")
    && !window.confirm(t("A subject has changes that are not saved. Build without them?"))) return;
  if (data.built && !window.confirm(t("Build a new schedule? The current one, with any swaps, is replaced."))) return;
  run(byId("generate-button"), async () => {
    const answer = await send("/api/schedule/generate", "POST", {}, "schedule-error");
    if (!answer) return;
    await load();
    showBuilt(answer);
  });
});

// What the build placed, and the lessons it could not place
function showBuilt(answer) {
  const lines = [...answer.unplaced.map((line) => t("Not placed: {line}", { line })), ...answer.problems];
  showResult(t("Built: {periods} placed.", { periods: plural(answer.placed, "period") }) + (lines.length ? t(" Check these:") : ""), lines);
}

byId("publish-button").addEventListener("click", () => run(byId("publish-button"), async () => {
  if (!await send("/api/schedule/published", "PUT", { published: !data.published }, "schedule-error")) return;
  await load();
}));

// --- the timetable ------------------------------------------------------------------------

function renderViewSelect() {
  const select = byId("view-select");
  const keep = select.value;
  const sections = data.sections.map((section) => new Option(t("Section: {name}", { name: section.name }), `s:${section.id}`));
  const teachers = data.teachers.map((teacher) => new Option(t("Teacher: {name}", { name: teacher.name }), `t:${teacher.id}`));
  const all = data.built ? [new Option(t("All sections"), "all:sections"), new Option(t("All teachers"), "all:teachers")] : [];
  select.replaceChildren(new Option(data.built ? t("Choose a section or a teacher") : t("Build the schedule first"), ""),
    ...all, ...sections, ...teachers);
  if ([...select.options].some((option) => option.value === keep)) select.value = keep;
  showTimetable();
}

// The cell of a section's timetable: the subject and its teacher. Tap two cells to swap them.
function sectionCell(cell, day, period) {
  const td = el("td", "swap-cell");
  td.style.cursor = "pointer";
  if (picked && picked.day === day && picked.period === period) td.classList.add("table-primary");
  if (cell) td.append(el("div", "fw-semibold", cell.subject), el("div", "text-body-secondary", cell.teacher));
  else td.append(el("span", "text-body-secondary", t("Free")));
  td.addEventListener("click", () => tapCell(day, period));
  return td;
}

async function tapCell(day, period) {
  if (!picked) {
    picked = { day, period };
    showTimetable();
    return;
  }
  if (picked.day === day && picked.period === period) {
    picked = null;
    showTimetable();
    return;
  }
  const first = picked;
  picked = null;
  const sectionId = Number(byId("view-select").value.slice(2));
  const answer = await send("/api/schedule/swap", "POST",
    { section_id: sectionId, a: [first.day, first.period], b: [day, period] }, "schedule-error");
  const box = byId("swap-result");
  box.replaceChildren();
  if (answer && answer.warnings.length) {
    box.append(el("div", "fw-semibold", t("Swapped. These rules are now broken:")));
    const list = el("ul", "mb-0");
    list.append(...answer.warnings.map((line) => el("li", "", line)));
    box.append(list);
  }
  box.classList.toggle("d-none", !(answer && answer.warnings.length));
  await load();
}

// A section's cell in the view of all: the subject and its teacher, only to look at.
function plainSectionCell(cell) {
  const td = el("td");
  if (cell) td.append(el("div", "fw-semibold", cell.subject), el("div", "text-body-secondary", cell.teacher));
  return td;
}

// One timetable of the view of all: its name, an Open button (to swap periods there), and the table.
function timetableBlock(grid, by) {
  const block = el("section", "mb-4");
  const top = el("div", "d-flex justify-content-between align-items-center gap-2 mb-1");
  const name = el("div");
  name.append(el("div", "fw-semibold", grid.title), el("div", "small text-body-secondary", grid.details));
  const open = el("button", "btn btn-sm btn-outline-secondary bi bi-pencil", ` ${t("Open")}`);
  open.type = "button";
  open.setAttribute("aria-label", `${t("Open")}: ${grid.title}`);
  open.addEventListener("click", () => {
    byId("view-select").value = `${by === "sections" ? "s" : "t"}:${grid.id}`;
    byId("view-select").dispatchEvent(new Event("change"));
    byId("view-select").scrollIntoView({ block: "center" });
  });
  top.append(name, open);
  const wrap = el("div", "table-responsive");
  const table = el("table", "table table-bordered align-middle text-center bg-body small mb-0");
  const head = el("thead");
  const body = el("tbody");
  table.append(head, body);
  wrap.append(table);
  scheduleGrid(grid, by === "sections" ? plainSectionCell : teacherCell, head, body);
  block.append(top, wrap);
  return block;
}

async function showAllTimetables(by) {
  try {
    const response = await apiFetch(`/api/schedule/grids/${by}`);
    if (!response) return;
    const answer = await response.json();
    if (byId("view-select").value !== `all:${by}`) return; // another view was picked meanwhile
    if (!response.ok) {
      showError("schedule-error", answer.error || t("Could not load the timetable."));
      return;
    }
    byId("view-note").textContent = t("Tap Open on a timetable to change it.");
    byId("schedule-all").replaceChildren(...answer.grids.map((grid) => timetableBlock(grid, by)));
  } catch {
    showError("schedule-error", t("Cannot reach the server. Check your connection."));
  }
}

async function showTimetable() {
  const value = byId("view-select").value;
  const all = value.startsWith("all:");
  const table = byId("schedule-table");
  table.classList.toggle("d-none", !value || all);
  byId("schedule-all").classList.toggle("d-none", !all);
  byId("schedule-all").replaceChildren();
  byId("view-note").textContent = all ? t("Loading...") : "";
  if (!value) return;
  if (all) {
    await showAllTimetables(value.slice(4));
    return;
  }
  const isSection = value.startsWith("s:");
  const url = `/api/schedule/${isSection ? "sections" : "teachers"}/${value.slice(2)}/grid`;
  try {
    const response = await apiFetch(url);
    if (!response) return;
    const grid = await response.json();
    if (byId("view-select").value !== value) return; // another view was picked meanwhile
    if (!response.ok) {
      showError("schedule-error", grid.error || t("Could not load the timetable."));
      return;
    }
    byId("view-note").textContent = [grid.details, isSection ? t("Tap two periods to swap them.") : ""].filter(Boolean).join(" · ");
    scheduleGrid(grid, isSection ? sectionCell : teacherCell);
  } catch {
    showError("schedule-error", t("Cannot reach the server. Check your connection."));
  }
}

byId("view-select").addEventListener("change", () => {
  picked = null;
  byId("swap-result").classList.add("d-none");
  showTimetable();
});

load();
