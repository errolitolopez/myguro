// Schedule page (admin): the school days and class hours, the same for every section. The admin writes when the day
// starts and how many minutes each subject and break takes; the times are computed from those, top to bottom.
// Uses byId, el, run, send, data, load() and showResult() from schedule.js.

const LAST_MINUTE = 23 * 60 + 59;
const NEW_BREAK_MINUTES = 15;

const weekRows = () => [...byId("week-periods").children];
const isBreak = (row) => row.querySelector("select").value === "break";
const minutesOf = (input) => (Number.isInteger(Number(input.value)) && Number(input.value) > 0 ? Number(input.value) : null);

// toMinutes("6:50") -> 410, since midnight; null for an empty time field
function toMinutes(clock) {
  if (!clock) return null;
  const [hour, minute] = clock.split(":").map(Number);
  return hour * 60 + minute;
}

// toClock(410) -> "06:50", as a time field and the server want it
const toClock = (total) => `${String(Math.floor(total / 60)).padStart(2, "0")}:${String(total % 60).padStart(2, "0")}`;

// clockText(785) -> "1:05 PM"
const clockText = (total) => `${Math.floor(total / 60) % 12 || 12}:${String(total % 60).padStart(2, "0")} ${total < 720 ? "AM" : "PM"}`;

function renderWeek() {
  const { all_days: names, days, times } = data.week;
  byId("week-days").replaceChildren(...names.map((name, number) => {
    const line = el("div", "form-check form-check-inline");
    const box = el("input", "form-check-input");
    box.type = "checkbox";
    box.id = `week-day-${number}`;
    box.value = number;
    box.checked = days.includes(number);
    const label = el("label", "form-check-label", name);
    label.htmlFor = box.id;
    line.append(box, label);
    return line;
  }));
  byId("week-start").value = toClock(toMinutes(times[0][0]));
  byId("week-minutes").value = data.period_minutes;
  const rows = [];
  times.forEach(([start, end], was) => {
    const pause = was ? toMinutes(start) - toMinutes(times[was - 1][1]) : 0;
    if (pause) rows.push(weekRow("break", pause));
    // was: its place now, so the server knows which period moved, changed its time or is gone
    rows.push(weekRow("subject", toMinutes(end) - toMinutes(start), was));
  });
  byId("week-periods").replaceChildren(...rows);
  computeWeek();
}

// One line of the day: Subject or Break time, its minutes, the computed time, and its buttons
function weekRow(kind, minutes, was = null) {
  const row = el("div", "d-flex flex-wrap align-items-center gap-2 mb-2");
  if (was !== null) row.dataset.was = was;
  const select = el("select", "form-select form-select-sm w-auto");
  select.append(new Option("", "subject"), new Option(t("Break time"), "break")); // the first is numbered in computeWeek
  select.value = kind;
  select.setAttribute("aria-label", t("Subject or break"));
  const length = el("input", "form-control form-control-sm");
  length.type = "number";
  length.min = 1;
  length.value = minutes;
  length.style.width = "5rem";
  length.setAttribute("aria-label", t("Minutes"));
  const button = (icon, name, look, action) => {
    const item = el("button", `btn btn-sm ${look} bi ${icon}`);
    item.type = "button";
    item.setAttribute("aria-label", name);
    item.addEventListener("click", () => {
      action();
      computeWeek();
    });
    return item;
  };
  // Only a break moves: the subjects' lines are all alike, and moving one would move its classes too
  const move = el("span", "d-flex gap-1 week-move");
  move.append(
    button("bi-arrow-up", t("Move up"), "btn-outline-secondary", () => { if (row.previousElementSibling) row.previousElementSibling.before(row); }),
    button("bi-arrow-down", t("Move down"), "btn-outline-secondary", () => { if (row.nextElementSibling) row.nextElementSibling.after(row); }));
  row.append(select, length, el("span", "small text-body-secondary", t("min")), el("span", "small fw-semibold text-nowrap week-time"),
    move, button("bi-trash", t("Delete"), "btn-outline-danger", () => row.remove()));
  return row;
}

// Numbers the subjects and writes every line's time. Returns the periods for the server, or null when a minutes field or
// the start is empty, or the day goes past midnight (the lines from there on show no time).
function computeWeek() {
  let now = toMinutes(byId("week-start").value);
  let number = 0;
  const periods = [];
  weekRows().forEach((row) => {
    const pause = isBreak(row);
    if (!pause) number += 1;
    row.querySelector("option").textContent = t("Subject {number}", { number: pause ? number + 1 : number });
    row.querySelector(".week-move").classList.toggle("d-none", !pause);
    const minutes = minutesOf(row.querySelector("input"));
    const end = now === null || minutes === null || now + minutes > LAST_MINUTE ? null : now + minutes;
    row.querySelector(".week-time").textContent = end === null ? "" : `${clockText(now)} - ${clockText(end)}`;
    if (!pause && end !== null) {
      periods.push({ start: toClock(now), end: toClock(end), was: row.dataset.was === undefined ? null : Number(row.dataset.was) });
    }
    now = end;
  });
  return now === null ? null : periods;
}

byId("week-start").addEventListener("input", computeWeek);
byId("week-periods").addEventListener("input", computeWeek);
// One number for every subject; a subject that is longer or shorter can be changed on its own line after
byId("week-minutes").addEventListener("input", () => {
  if (minutesOf(byId("week-minutes")) === null) return;
  weekRows().filter((row) => !isBreak(row)).forEach((row) => { row.querySelector("input").value = byId("week-minutes").value; });
  computeWeek();
});

function addWeekRow(kind, minutes) {
  const row = weekRow(kind, minutes);
  byId("week-periods").append(row);
  computeWeek();
  row.querySelector("input").focus();
}

byId("week-add").addEventListener("click", () => addWeekRow("subject", minutesOf(byId("week-minutes")) || data.period_minutes));
byId("week-add-break").addEventListener("click", () => addWeekRow("break", NEW_BREAK_MINUTES));

byId("week-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const periods = computeWeek();
  if (periods === null) {
    showError("week-error", t("Write the start of the day and the minutes of every line. The day must end before midnight."));
    return;
  }
  run(byId("week-save"), async () => {
    const body = { days: [...byId("week-days").querySelectorAll("input:checked")].map((box) => Number(box.value)), periods };
    let answer = await send("/api/schedule/week", "PUT", body, "week-error");
    if (answer && !answer.saved) { // classes would leave the timetable: only after a yes
      if (!window.confirm(t("{count} in the timetable are on a day or period you removed. They will be taken out and listed as not placed, and teachers will not see the schedule until you publish it again. Continue?",
        { count: plural(answer.lost, "class", "classes") }))) return;
      answer = await send("/api/schedule/week", "PUT", { ...body, sure: true }, "week-error");
    }
    if (!answer) return;
    picked = null; // a period tapped for a swap may be another one now
    await load();
    showResult(data.built ? t("Days and class hours saved. Build the schedule again to use them.") : t("Days and class hours saved."), data.problems);
  });
});
