// Schedule page (admin): two timetables side by side. Tapping two periods trades their times; the server tries the
// list of moves each time and answers with both tables and what is wrong. Nothing is saved until Save.
// Uses byId, el, run, data and load() from schedule.js.

let moves = []; // the unsaved moves, in order: {a: {view, day, period}, b: {...}}, or {place: {section_id, subject}, day, period}
let placingTrade = null; // the subject that is not in the timetable, chosen to go to the next tapped period
let tradeMissing = []; // the subjects that are not placed after the moves: [{section_id, subject, teacher_id, count}]
let firstTap = null; // the period tapped first: {side, view, day, period}
let tradeGrids = null; // the two tables of the last answer
let tradeBusy = false; // a tap while the server answers is ignored, so moves stay in order

const SIDES = ["left", "right"];
// fillTrade("left", "t") lists every teacher on the left side, fillTrade("left", "s") every section
function fillTrade(side, kind) {
  byId(`trade-${side}-kind`).value = kind;
  const items = kind === "s" ? data.sections : data.teachers;
  byId(`trade-${side}`).replaceChildren(...items.map((item) => new Option(item.name, `${kind}:${item.id}`)));
}

const tradeViews = () => SIDES.map((side) => byId(`trade-${side}`).value);

// Sends the moves. Returns the server's answer, or null after showing the error.
async function sendTrade(list, save = false) {
  tradeBusy = true;
  try {
    const response = await apiFetch("/api/schedule/trade", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ moves: list, views: tradeViews(), save }),
    });
    if (!response) return null;
    const answer = await response.json();
    if (response.ok) {
      hideError("trade-error");
      return answer;
    }
    showError("trade-error", answer.error || t("Something went wrong."));
  } catch {
    showError("trade-error", t("Cannot reach the server. Check your connection."));
  } finally {
    tradeBusy = false;
  }
  return null;
}

// Try this list of moves; it becomes the current one only when the server accepts it.
async function tryMoves(list) {
  const answer = await sendTrade(list);
  if (answer) {
    moves = list;
    tradeGrids = answer.grids;
    tradeMissing = answer.missing;
    showTradeLines("trade-problems", "trade-problem-list", answer.problems);
    showTradeLines("trade-warnings", "trade-warning-list", answer.warnings);
    byId("trade-save").disabled = !moves.length || answer.problems.length > 0;
  }
  drawTrade();
  return answer !== null;
}

function showTradeLines(boxId, listId, lines) {
  byId(listId).replaceChildren(...lines.map((line) => el("li", "", line)));
  byId(boxId).classList.toggle("d-none", !lines.length);
}

function drawTrade() {
  byId("trade-undo").disabled = !moves.length;
  if (!moves.length) byId("trade-save").disabled = true;
  byId("trade-count").textContent = moves.length
    ? t("Changes not saved yet: {count}", { count: moves.length }) : t("No changes yet.");
  if (!tradeGrids) return;
  SIDES.forEach((side, index) => {
    const grid = tradeGrids[index];
    const emptied = new Set(grid.emptied.map(([day, period]) => `${day}-${period}`));
    scheduleGrid(grid, (cell, day, period) => tradeCell(side, cell, day, period, emptied.has(`${day}-${period}`)),
      byId(`trade-${side}-head`), byId(`trade-${side}-body`));
    drawTradeMissing(side);
  });
}

// The subjects of this side's section or teacher that are not placed; a teacher's also say which section
function drawTradeMissing(side) {
  const [kind, id] = byId(`trade-${side}`).value.split(":");
  const items = tradeMissing.filter((item) => item[kind === "s" ? "section_id" : "teacher_id"] === Number(id));
  const sectionOf = (item) => (data.sections.find((section) => section.id === item.section_id) || {}).name || "";
  const isChosen = (item) => placingTrade !== null && placingTrade.section_id === item.section_id && placingTrade.subject === item.subject;
  byId(`trade-${side}-missing`).replaceChildren(...missingLine(items, isChosen, (item) => {
    placingTrade = isChosen(item) ? null : { section_id: item.section_id, subject: item.subject };
    firstTap = null;
    drawTrade();
  }, (item) => (kind === "s" ? item.subject : `${sectionOf(item)}: ${item.subject}`)));
}

// A period as a button in its cell: blue = tapped, red = clashes, green = changed and not saved yet.
function tradeCell(side, cell, day, period, emptied) {
  const td = el("td", "p-0");
  const tapped = firstTap && firstTap.side === side && firstTap.day === day && firstTap.period === period;
  if (tapped) td.classList.add("table-primary");
  else if (cell && cell.clash) td.classList.add("table-danger");
  else if ((cell && cell.changed) || emptied) td.classList.add("table-success");
  const button = el("button", "btn btn-sm border-0 w-100 h-100 text-reset");
  button.type = "button";
  button.setAttribute("aria-pressed", tapped ? "true" : "false");
  if (cell) {
    button.append(el("div", "fw-semibold", cell.subject), el("div", "text-body-secondary", cell.teacher || cell.section));
  } else {
    button.append(el("span", "text-body-secondary", t("Free")));
  }
  button.addEventListener("click", () => tapTrade(side, day, period));
  td.append(button);
  return td;
}

async function tapTrade(side, day, period) {
  if (tradeBusy) return;
  hideError("trade-error");
  if (placingTrade) { // only the time of the tapped period counts, so either table can be used
    const place = placingTrade;
    if (await tryMoves([...moves, { place, day, period }])) {
      if (!tradeMissing.some((item) => item.section_id === place.section_id && item.subject === place.subject)) placingTrade = null;
      drawTrade();
    }
    return;
  }
  const tap = { side, view: byId(`trade-${side}`).value, day, period };
  const first = firstTap;
  if (!first) {
    firstTap = tap;
    drawTrade();
    return;
  }
  firstTap = null;
  if (first.side === side && first.day === day && first.period === period) { // the same one again: let go of it
    drawTrade();
    return;
  }
  const place = ({ view, day: d, period: p }) => ({ view, day: d, period: p });
  await tryMoves([...moves, { a: place(first), b: place(tap) }]);
}

byId("trade-undo").addEventListener("click", () => {
  if (tradeBusy || !moves.length) return;
  firstTap = null;
  placingTrade = null;
  tryMoves(moves.slice(0, -1));
});

byId("trade-save").addEventListener("click", () => {
  if (tradeBusy) return;
  run(byId("trade-save"), async () => {
    const answer = await sendTrade(moves, true);
    if (!answer) return;
    moves = [];
    bootstrap.Modal.getOrCreateInstance(byId("schedule-trade-modal")).hide();
    await load();
    showResult(t("The changes are saved."), data.problems);
  });
});

// Another timetable on one side: the unsaved moves stay, only the tables change.
SIDES.forEach((side) => {
  const show = () => {
    firstTap = null;
    placingTrade = null;
    tryMoves(moves);
  };
  byId(`trade-${side}`).addEventListener("change", show);
  byId(`trade-${side}-kind`).addEventListener("change", (event) => {
    fillTrade(side, event.target.value);
    show();
  });
});

byId("schedule-trade-modal").addEventListener("show.bs.modal", () => {
  moves = [];
  firstTap = null;
  placingTrade = null;
  tradeMissing = [];
  tradeGrids = null;
  hideError("trade-error");
  const now = byId("view-select").value; // start with the timetable that is open on the page
  const kind = now.startsWith("t:") || now === "all:teachers" ? "t" : "s";
  SIDES.forEach((side) => fillTrade(side, kind));
  if (/^[st]:/.test(now)) byId("trade-left").value = now;
  const other = [...byId("trade-right").options].find((option) => option.value !== byId("trade-left").value);
  if (other) byId("trade-right").value = other.value;
  tryMoves([]);
});

// Closing with unsaved changes asks first.
byId("schedule-trade-modal").addEventListener("hide.bs.modal", (event) => {
  if (moves.length && !window.confirm(t("Close without saving the changes?"))) event.preventDefault();
});
