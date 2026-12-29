// Schedule page (admin): the school days and class hours, the same for every section. Uses byId, el, run, send, data,
// load() and showResult() from schedule.js.

const weekRows = () => [...byId("week-periods").children];

// clockInput("6:50") -> "06:50", as a time field wants it
const clockInput = (clock) => clock.padStart(5, "0");

// addMinutes("10:25", 50) -> "11:15"; stops at the end of the day
function addMinutes(clock, minutes) {
  const [hour, minute] = clock.split(":").map(Number);
  const total = Math.min(hour * 60 + minute + minutes, 23 * 60 + 59);
  return `${String(Math.floor(total / 60)).padStart(2, "0")}:${String(total % 60).padStart(2, "0")}`;
}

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
  // was: its place now, so the server knows which period moved, changed its time or is gone
  byId("week-periods").replaceChildren(...times.map(([start, end], was) => weekRow(clockInput(start), clockInput(end), was)));
  numberWeekRows();
}

// One period: its number, start and end time, and a delete button
function weekRow(start, end, was = null) {
  const row = el("div", "d-flex align-items-center gap-2 mb-2");
  if (was !== null) row.dataset.was = was;
  const field = (value, name) => {
    const input = el("input", "form-control form-control-sm");
    input.type = "time";
    input.value = value;
    input.dataset.field = name;
    return input;
  };
  const remove = el("button", "btn btn-sm btn-outline-danger bi bi-trash");
  remove.type = "button";
  remove.addEventListener("click", () => {
    row.remove();
    numberWeekRows();
  });
  row.append(el("span", "small text-nowrap week-number"), field(start, "start"), el("span", "", "-"), field(end, "end"), remove);
  return row;
}

// "Period 1", "Period 2" ... after a row is added or deleted, for the eyes and for screen readers
function numberWeekRows() {
  weekRows().forEach((row, index) => {
    const name = t("Period {number}", { number: index + 1 });
    row.querySelector(".week-number").textContent = name;
    row.querySelector("[data-field=start]").setAttribute("aria-label", t("{period} start time", { period: name }));
    row.querySelector("[data-field=end]").setAttribute("aria-label", t("{period} end time", { period: name }));
    row.querySelector("button").setAttribute("aria-label", t("Delete {period}", { period: name }));
  });
}

// The new period starts where the last one ends and is as long as the others
byId("week-add").addEventListener("click", () => {
  const last = weekRows().at(-1);
  const start = (last && last.querySelector("[data-field=end]").value) || "06:00";
  const row = weekRow(start, addMinutes(start, data.period_minutes));
  byId("week-periods").append(row);
  numberWeekRows();
  row.querySelector("input").focus();
});

byId("week-form").addEventListener("submit", (event) => {
  event.preventDefault();
  run(byId("week-save"), async () => {
    const body = {
      days: [...byId("week-days").querySelectorAll("input:checked")].map((box) => Number(box.value)),
      periods: weekRows().map((row) => ({ start: row.querySelector("[data-field=start]").value,
        end: row.querySelector("[data-field=end]").value, was: row.dataset.was === undefined ? null : Number(row.dataset.was) })),
    };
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
