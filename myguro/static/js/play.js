// Student game page: one question at a time against a timer, then right or wrong with the game points, then the
// next question. The server keeps the clock (a reload shows the same question with the time it really has left)
// and checks every answer; this page only shows what the server says. At the end: the score, the student's place
// and the top players.

const assignmentId = document.querySelector("main").dataset.assignmentId;
let game = null; // the last state from the server
let question = null; // the question on the screen (kept to show the right answer after it is answered)
let timer = null; // the countdown's interval
let sending = false; // an answer is on its way: a second tap or the timer must not send another

const LETTERS = "ABCDEFGHIJKL";
// A shape for each answer colour, so a student who can't tell the colours apart still finds their answer.
const SHAPES = ["bi-triangle-fill", "bi-diamond-fill", "bi-circle-fill", "bi-square-fill"];
const BLANK = /_{3,}/g;
const LOW_SECONDS = 5; // the timer turns red for the last few seconds
const VIEWS = ["start-view", "question-view", "result-view", "end-view"];

function el(tag, className = "", text = "") {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text) element.textContent = text;
  return element;
}

// showView("end-view") -> only that part of the page is shown
function showView(id) {
  VIEWS.forEach((view) => document.getElementById(view).classList.toggle("d-none", view !== id));
}

// pointsText(1250) -> "1,250 pts"
function pointsText(points) {
  return t("{points} pts", { points: points.toLocaleString() });
}

// scoreLine(game) -> "3 / 10 · 2,450 pts": questions answered so far and the game points
function scoreLine() {
  return `${game.answered} / ${game.total} · ${pointsText(game.points)}`;
}

// --- The countdown -------------------------------------------------------------------------

function stopTimer() {
  clearInterval(timer);
  timer = null;
}

// startTimer(12.5) counts down from the time the server says is left; at 0 the question is sent unanswered.
function startTimer(secondsLeft) {
  stopTimer();
  const deadline = performance.now() + secondsLeft * 1000;
  const bar = document.getElementById("timer-bar");
  const tick = () => {
    const left = Math.max(0, (deadline - performance.now()) / 1000);
    bar.querySelector(".progress-bar").style.width = `${(left / game.seconds) * 100}%`;
    bar.classList.toggle("is-low", left <= LOW_SECONDS);
    document.getElementById("timer-text").textContent = t("{seconds} s", { seconds: Math.ceil(left) });
    if (left <= 0) {
      stopTimer();
      sendAnswer(null);
    }
  };
  tick();
  timer = setInterval(tick, 250);
}

// --- Answering -----------------------------------------------------------------------------

// The answer buttons and boxes are turned off while the answer is on its way.
function lockAnswers() {
  document.getElementById("question-answer").querySelectorAll("button, input, select")
    .forEach((field) => (field.disabled = true));
}

async function sendAnswer(value) {
  if (sending || !question) return;
  sending = true;
  stopTimer();
  lockAnswers();
  hideError("game-error");
  try {
    const response = await apiFetch(`/api/play/${assignmentId}/answer`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question_id: question.id, answer: value }),
    });
    if (!response) return;
    const data = await response.json();
    if (!response.ok) {
      showError("game-error", data.error || t("Could not send your answer."));
      await loadGame(); // the server knows where the game really is
      return;
    }
    game = data.game;
    showResult();
  } catch {
    showError("game-error", t("Cannot reach the server. Check your connection."));
  } finally {
    sending = false;
  }
}

// A big coloured button for each choice (a letter and a shape too, not only a colour).
function choiceButtons(labels, values) {
  const box = el("div", "game-choices");
  labels.forEach((label, index) => {
    const button = el("button", "game-choice");
    button.type = "button";
    button.dataset.index = index;
    const shape = el("span", `bi ${SHAPES[index % SHAPES.length]}`);
    shape.setAttribute("aria-hidden", "true");
    button.append(shape, el("span", "", `${LETTERS[index]}. ${label}`));
    button.addEventListener("click", () => sendAnswer(values[index]));
    box.append(button);
  });
  return box;
}

// A full-width Answer button under the boxes of a typed answer.
function answerButton(read) {
  const button = el("button", "btn btn-lg btn-primary w-100 mt-3 bi bi-send", ` ${t("Answer")}`);
  button.type = "submit";
  const form = el("form");
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    sendAnswer(read());
  });
  return { form, button };
}

function typedAnswer() {
  const input = el("input", "form-control form-control-lg");
  input.type = "text";
  input.autocomplete = "off";
  input.setAttribute("aria-label", t("Your answer"));
  const { form, button } = answerButton(() => input.value);
  form.append(input, button);
  setTimeout(() => input.focus(), 0);
  return form;
}

// The sentence with a box for each ___, like the answer page.
function blanksAnswer(prompt) {
  const parts = prompt.split(BLANK);
  const inputs = [];
  const sentence = el("div", "fs-5 lh-lg preserve-lines");
  parts.forEach((part, index) => {
    sentence.append(part);
    if (index < parts.length - 1) {
      const input = el("input", "form-control d-inline-block blank-input mx-1");
      input.type = "text";
      input.autocomplete = "off";
      input.setAttribute("aria-label", t("Blank {number}", { number: index + 1 }));
      inputs.push(input);
      sentence.append(input);
    }
  });
  const { form, button } = answerButton(() => inputs.map((input) => input.value));
  form.append(sentence, button);
  setTimeout(() => inputs[0]?.focus(), 0);
  return form;
}

// A dropdown of the choices for each item.
function matchingAnswer() {
  const selects = question.items.map((item, index) => {
    const select = el("select", "form-select");
    select.id = `match-${index}`;
    select.append(new Option(t("Choose..."), ""));
    question.choices.forEach((choice, place) => select.append(new Option(`${LETTERS[place]}. ${choice}`, place)));
    return select;
  });
  const { form, button } = answerButton(() => selects.map((select) => (select.value === "" ? null : Number(select.value))));
  question.items.forEach((item, index) => {
    const label = el("label", "form-label mb-1 mt-2 preserve-lines", `${index + 1}. ${item}`);
    label.htmlFor = selects[index].id;
    form.append(label, selects[index]);
  });
  form.append(button);
  return form;
}

function showQuestion() {
  question = game.question;
  document.getElementById("question-number").textContent =
    ` ${t("Question {number} of {total}", { number: question.number, total: game.total })}`;
  document.getElementById("question-score").textContent = scoreLine();
  const prompt = document.getElementById("question-prompt");
  // A fill in the blank shows its sentence with the boxes inside it, so the prompt line is not repeated.
  prompt.textContent = question.type === "fill_blank" ? "" : question.prompt;
  prompt.classList.toggle("d-none", question.type === "fill_blank");

  let answer;
  if (question.type === "multiple_choice") answer = choiceButtons(question.choices, question.choices.map((_, index) => index));
  else if (question.type === "true_false") answer = choiceButtons([t("True"), t("False")], [true, false]);
  else if (question.type === "fill_blank") answer = blanksAnswer(question.prompt);
  else if (question.type === "matching") answer = matchingAnswer();
  else answer = typedAnswer();
  document.getElementById("question-answer").replaceChildren(answer);
  showView("question-view");
  if (question.time_left <= 0) sendAnswer(null); // the time ran out while the page was away
  else startTimer(question.time_left);
}

// --- After an answer ---------------------------------------------------------------------

// rightAnswerText() -> the right answer as words: "B. Hinduism", "True", "India, China", one line per matching item
function rightAnswerText(rightAnswer) {
  if (question.type === "multiple_choice") return `${LETTERS[rightAnswer]}. ${question.choices[rightAnswer]}`;
  if (question.type === "true_false") return rightAnswer ? t("True") : t("False");
  if (question.type === "fill_blank") return rightAnswer.join(", ");
  if (question.type === "matching") {
    return question.items.map((item, index) => `${item} → ${question.choices[rightAnswer[index]]}`).join("\n");
  }
  return rightAnswer;
}

function showResult() {
  const result = game.result;
  const title = document.getElementById("result-title");
  let text = t("Wrong");
  let className = "game-result-wrong bi bi-x-circle-fill";
  if (!result.in_time) text = t("Time's up");
  else if (result.right) {
    text = t("Right!");
    className = "game-result-right bi bi-check-circle-fill";
  } else if (result.earned > 0) {
    text = t("Partly right");
    className = "game-result-right bi bi-check-circle";
  }
  title.className = `fw-semibold ${className}`;
  title.textContent = ` ${text}`;
  document.getElementById("result-score").textContent = scoreLine();
  document.getElementById("result-points").textContent = `+${pointsText(result.points)}`;
  const streak = document.getElementById("result-streak");
  streak.classList.toggle("d-none", result.streak < 2);
  streak.textContent = ` ${t("{count} right in a row", { count: result.streak })}`;
  // Showing the answer again is not needed when the student got it all right.
  document.getElementById("right-answer-label").classList.toggle("d-none", result.right);
  document.getElementById("right-answer").classList.toggle("d-none", result.right);
  document.getElementById("right-answer").textContent = rightAnswerText(result.right_answer);
  const next = document.getElementById("next-button");
  next.textContent = game.finished ? ` ${t("See my score")}` : ` ${t("Next question")}`;
  showView("result-view");
  next.focus();
}

// --- Start and end -------------------------------------------------------------------------

function showStart() {
  const button = document.getElementById("start-button");
  button.textContent = game.started ? ` ${t("Continue")}` : ` ${t("Start")}`;
  button.classList.toggle("d-none", game.closed);
  document.getElementById("start-closed").classList.toggle("d-none", !game.closed);
  showView("start-view");
}

function topRow(player) {
  const row = el("li", `list-group-item d-flex justify-content-between align-items-center gap-2${player.me ? " fw-semibold" : ""}`);
  row.value = player.rank; // players with the same points share a place
  const name = el("span", "me-auto ms-2", player.me ? t("{name} (you)", { name: player.name }) : player.name);
  row.append(name, el("span", "text-nowrap", pointsText(player.points)));
  return row;
}

function showEnd() {
  const answeredRight = t("{right} of {total} right", { right: game.right, total: game.total });
  document.getElementById("end-ring").replaceChildren(scoreRing(game.right, game.total));
  document.getElementById("end-points").textContent = pointsText(game.points);
  document.getElementById("end-right").textContent = answeredRight;
  const board = game.leaderboard;
  document.getElementById("end-rank").textContent = board && board.rank
    ? t("Place {rank} of {players}", { rank: board.rank, players: board.players }) : "";
  document.getElementById("end-note").textContent = game.paper
    ? t("Your teacher scored this from your paper.")
    : game.late ? t("Submitted late.") : "";
  const list = document.getElementById("top-list");
  if (board && board.top.length) list.replaceChildren(...board.top.map(topRow));
  else list.replaceChildren(el("li", "list-group-item text-body-secondary", t("Nobody has played yet.")));
  document.getElementById("retry-button").classList.toggle("d-none", !game.can_retry);
  document.getElementById("review-link").href = `/my-activities/${assignmentId}`;
  showView("end-view");
}

function render() {
  document.title = t("{title} · MyGuro", { title: game.title });
  document.getElementById("game-title").textContent = game.title;
  document.getElementById("game-details").textContent = [game.subject, game.class_name, game.teacher]
    .filter(Boolean).join(" · ");
  document.getElementById("start-count").textContent =
    t("{count} questions · {seconds} s each", { count: game.total, seconds: game.seconds });
  if (game.finished) showEnd();
  else if (game.question) showQuestion();
  else showStart();
}

async function loadGame() {
  try {
    const response = await apiFetch(`/api/play/${assignmentId}`);
    if (!response) return;
    if (response.status === 404) {
      window.location.href = "/my-activities";
      return;
    }
    if (!response.ok) {
      showError("game-error", t("Could not load the game."));
      return;
    }
    game = (await response.json()).game;
    render();
  } catch {
    showError("game-error", t("Cannot reach the server. Check your connection."));
  }
}

// POST to the game (next, or try again) with a busy button, then show what the server answers.
async function post(button, url, failure) {
  const stopLoading = startLoading(button);
  if (!stopLoading) return;
  hideError("game-error");
  try {
    const response = await apiFetch(url, { method: "POST" });
    if (!response) return;
    const data = await response.json();
    if (!response.ok) {
      showError("game-error", data.error || failure);
      return;
    }
    if (data.game) {
      game = data.game;
      render();
    } else {
      await loadGame();
    }
  } catch {
    showError("game-error", t("Cannot reach the server. Check your connection."));
  } finally {
    stopLoading();
  }
}

document.getElementById("start-button").addEventListener("click", (event) =>
  post(event.currentTarget, `/api/play/${assignmentId}/next`, t("Could not start the game.")));

document.getElementById("next-button").addEventListener("click", (event) => {
  if (game.finished) {
    if (game.right === game.total) confetti();
    showEnd();
    return;
  }
  post(event.currentTarget, `/api/play/${assignmentId}/next`, t("Could not load the next question."));
});

// Play again: a new attempt (the same route as Try again on the answer page), then its first question.
document.getElementById("retry-button").addEventListener("click", async (event) => {
  const button = event.currentTarget;
  const stopLoading = startLoading(button);
  if (!stopLoading) return;
  hideError("game-error");
  try {
    const response = await apiFetch(`/api/my-activities/${assignmentId}/retry`, { method: "POST" });
    if (!response) return;
    if (!response.ok) {
      showError("game-error", (await response.json()).error || t("Could not start again."));
      return;
    }
    await loadGame();
  } catch {
    showError("game-error", t("Cannot reach the server. Check your connection."));
  } finally {
    stopLoading();
  }
});

document.getElementById("refresh-button").addEventListener("click", loadGame);

loadGame();
