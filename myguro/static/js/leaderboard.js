// Teacher: the leaderboard of a game, to show on a projector while the class plays. Every student ranked by game
// points, the top three in big cards. It reloads by itself every few seconds while the tab is on screen (not
// faster: the free PythonAnywhere plan has one worker, and the students' answers come first).

const assignmentId = document.querySelector("main").dataset.assignmentId;
const REFRESH_SECONDS = 5;
const PLACES = ["1st place", "2nd place", "3rd place"];
const STATUS = {
  finished: ["text-bg-success", "Finished"],
  playing: ["text-bg-info", "Playing"],
  not_started: ["text-bg-light border", "Not started"],
};
let refreshTimer = null;

function el(tag, className = "", text = "") {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text) element.textContent = text;
  return element;
}

// pointsText(1250) -> "1,250 pts"
function pointsText(points) {
  return t("{points} pts", { points: points.toLocaleString() });
}

// statusBadge("playing") -> <span class="badge text-bg-info">Playing</span>
function statusBadge(status) {
  const [className, text] = STATUS[status];
  return el("span", `badge ${className}`, t(text));
}

function podiumCard(student, index) {
  const column = el("div", "col-12 col-md-4");
  const card = el("section", `card h-100${student.rank === 1 ? " game-podium-1" : ""}`);
  const titleId = `podium-${index}`;
  card.setAttribute("aria-labelledby", titleId);
  const header = el("div", "card-header");
  const title = el("span", "fw-semibold bi bi-trophy", ` ${t(PLACES[student.rank - 1] || PLACES[2])}`);
  title.id = titleId;
  header.append(title);
  const body = el("div", "card-body text-center");
  body.append(el("div", "fs-4 fw-semibold text-truncate", student.name),
    el("div", "game-points", pointsText(student.points)),
    el("div", "small text-body-secondary", t("{right} right", { right: student.right })));
  card.append(header, body);
  column.append(card);
  return column;
}

function studentRow(student, total) {
  const row = el("li", "list-group-item d-flex align-items-center gap-3");
  const left = el("div", "flex-grow-1 min-w-0");
  left.append(el("div", "fw-semibold text-truncate", student.name),
    el("div", "small text-body-secondary",
      t("{right} right · {answered} / {total} answered", { right: student.right, answered: student.answered, total })));
  row.append(el("span", "fs-5 fw-bold text-body-secondary", `${student.rank}.`), left, statusBadge(student.status),
    el("span", "game-points text-nowrap", pointsText(student.points)));
  return row;
}

function render(board) {
  const { assignment, students, summary } = board;
  document.title = t("{title} · Leaderboard · MyGuro", { title: assignment.title });
  document.getElementById("board-title").textContent = assignment.title;
  document.getElementById("board-details").textContent = [
    assignment.class_name,
    t("{count} questions · {seconds} s each", { count: assignment.total, seconds: assignment.seconds }),
  ].join(" · ");
  document.getElementById("board-summary").replaceChildren(
    el("span", "badge text-bg-success", t("{count} finished", { count: summary.finished })),
    el("span", "badge text-bg-info", t("{count} playing", { count: summary.playing })),
    el("span", "badge text-bg-light border", t("{count} not started", { count: summary.not_started })),
  );
  // Only students with points are on the podium, so an empty game does not crown anyone.
  const top = students.filter((student) => student.points > 0 && student.rank <= 3).slice(0, 3);
  document.getElementById("podium").replaceChildren(...top.map(podiumCard));
  document.getElementById("board-empty").classList.toggle("d-none", students.length > 0);
  document.getElementById("board-list").replaceChildren(...students.map((student) => studentRow(student, assignment.total)));
  document.getElementById("board-updated").textContent =
    t("Updated {time}", { time: new Date().toLocaleTimeString([], { hour: "numeric", minute: "2-digit", second: "2-digit" }) });
}

async function loadBoard() {
  try {
    const response = await apiFetch(`/api/assignments/${assignmentId}/leaderboard`);
    if (!response) return;
    if (response.status === 404) {
      window.location.href = "/activities";
      return;
    }
    if (!response.ok) {
      showError("board-error", t("Could not load the leaderboard."));
      return;
    }
    hideError("board-error");
    render((await response.json()).leaderboard);
  } catch {
    showError("board-error", t("Cannot reach the server. Check your connection."));
  }
}

// Reload only while the page is on screen: a tab left open in the background asks the server nothing.
function keepRefreshing() {
  clearInterval(refreshTimer);
  refreshTimer = document.hidden ? null : setInterval(loadBoard, REFRESH_SECONDS * 1000);
}

document.addEventListener("visibilitychange", () => {
  if (!document.hidden) loadBoard();
  keepRefreshing();
});

loadBoard();
keepRefreshing();
