// Student answer page: shows the sheet one part (activity section) per page, with the text sections before it;
// the student marks a part as done to go on to the next one, and a part done can be read but not changed. Saves answers automatically
// while the student works, and submits. After submitting, the questions are shown read-only
// and blank (the student's answers are not shown back, except on a question the teacher left a
// remark on: that one shows the student's answer and the remark), with the score (short answers wait
// for the teacher). If the activity allows more submissions, Try again starts the next
// attempt with the same answers; the latest counts.

const assignmentId = document.querySelector("main").dataset.assignmentId;
let activity = null;
let answers = {}; // question id -> answer (choice index, true/false, text, or a list per blank)
let changedIds = new Set(); // questions changed since the last save
let saveTimer = null;
let saving = null; // the save request in progress, if any
let pages = []; // while answering: [{sections, part}], see answerPages()
let pageIndex = 0; // the page on screen

const LETTERS = "ABCDEFGHIJKL";
const BLANK = /_{3,}/g;
// ms after the last change. Long on purpose: the free PythonAnywhere plan has one worker and a
// daily CPU quota, so fewer saves are kinder. The Save progress button saves right away.
const SAVE_DELAY = 3000;
const SAVE_COOLDOWN = 2000; // ms the Save progress button stays off after a click

const saveStatus = document.getElementById("save-status");
const submitModal = bootstrap.Modal.getOrCreateInstance(document.getElementById("submit-modal"));
const doneModal = bootstrap.Modal.getOrCreateInstance(document.getElementById("done-modal"));

function el(tag, className = "", text = "") {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text) element.textContent = text;
  return element;
}

// The student's own answer written out, for the review next to a remark:
// "B. Hinduism", "True", "1) India   2) China", "Item → B. Choice" (one line per matching item)
function answerText(question, value) {
  if (value === null || value === undefined) return t("No answer");
  if (question.type === "multiple_choice") return `${LETTERS[value]}. ${question.choices[value]}`;
  if (question.type === "true_false") return value ? t("True") : t("False");
  if (question.type === "fill_blank") return value.map((item, index) => `${index + 1}) ${item || "—"}`).join("   ");
  if (question.type === "matching") {
    return value.map((pick, index) =>
      `${question.items[index]} → ${pick === null ? "—" : `${LETTERS[pick]}. ${question.choices[pick]}`}`).join("\n");
  }
  return value;
}

function isAnswered(value) {
  if (value === null || value === undefined) return false;
  if (typeof value === "string") return value.trim() !== "";
  if (Array.isArray(value)) {
    return value.some((item) => (typeof item === "string" ? item.trim() !== "" : item !== null));
  }
  return true; // a choice index or true/false
}

function allQuestions() {
  return activity.sections.flatMap((section) => section.questions);
}

function unansweredCount(questions) {
  return questions.filter((question) => !isAnswered(answers[question.id])).length;
}

// "Part 2 of 4 · 3 of 10 answered" (no part on a sheet of one page)
function showProgress() {
  const questions = allQuestions();
  const answered = questions.length - unansweredCount(questions);
  const text = t("{answered} of {questions} answered", { answered, questions: questions.length });
  document.getElementById("progress").textContent = pages.length > 1
    ? `${t("Part {number} of {count}", { number: pageIndex + 1, count: pages.length })} · ${text}` : text;
}

// --- Saving as they go -------------------------------------------------------------

function setAnswer(questionId, value) {
  answers[questionId] = value;
  changedIds.add(questionId);
  showProgress();
  saveStatus.textContent = t("Not saved yet...");
  clearTimeout(saveTimer);
  saveTimer = setTimeout(saveAnswers, SAVE_DELAY);
}

// savedText() -> "Saved at 3:42 PM"
function savedText() {
  return t("Saved at {time}", { time: new Date().toLocaleTimeString([], { hour: "numeric", minute: "2-digit", hour12: true }) });
}

// Sends only the changed answers. Empty answers are sent as null (removes them).
async function saveAnswers() {
  clearTimeout(saveTimer);
  if (changedIds.size === 0) return true;
  if (saving) await saving; // one save at a time
  const sending = {};
  for (const id of changedIds) sending[id] = isAnswered(answers[id]) ? answers[id] : null;
  changedIds = new Set();
  saveStatus.textContent = t("Saving...");

  saving = (async () => {
    try {
      const response = await apiFetch(`/api/my-activities/${assignmentId}/answers`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ answers: sending }),
        keepalive: true, // still sent if the page is closing
      });
      if (!response) return false;
      if (!response.ok) {
        const data = await response.json();
        // The server did not keep these (for example it is under maintenance): send them with the next save.
        Object.keys(sending).forEach((id) => changedIds.add(Number(id)));
        saveStatus.textContent = data.error || t("Could not save.");
        return false;
      }
      saveStatus.textContent = savedText();
      return true;
    } catch {
      // Try again with the next change; keep these answers marked as not saved.
      Object.keys(sending).forEach((id) => changedIds.add(Number(id)));
      saveStatus.textContent = t("Not saved — check your connection");
      return false;
    }
  })();
  const ok = await saving;
  saving = null;
  return ok;
}

// Save progress button: saves now instead of waiting for the delay.
document.getElementById("save-button").addEventListener("click", async (event) => {
  const button = event.currentTarget;
  const stopLoading = startLoading(button);
  if (!stopLoading) return;
  try {
    // Nothing changed since the last save still counts as saved.
    if (await saveAnswers()) saveStatus.textContent = savedText();
  } finally {
    stopLoading();
    // Short pause so fast repeated clicks cannot flood the free server.
    button.disabled = true;
    setTimeout(() => (button.disabled = false), SAVE_COOLDOWN);
  }
});

// Save right away when the student leaves the page or switches apps (common on phones).
document.addEventListener("visibilitychange", () => {
  if (document.visibilityState === "hidden") saveAnswers();
});
window.addEventListener("beforeunload", (event) => {
  if (changedIds.size > 0) {
    saveAnswers();
    event.preventDefault();
  }
});

// --- Questions -----------------------------------------------------------------------

function choiceQuestion(question, options, locked) {
  const group = el("div", "answer-choices mt-2");
  options.forEach(([value, label], index) => {
    // The whole row is the tap target (answer-choice in glass.css), not just the small round button.
    const row = el("div", "form-check answer-choice");
    const radio = el("input", "form-check-input");
    radio.type = "radio";
    radio.name = `q-${question.id}`;
    radio.id = `q-${question.id}-${index}`;
    radio.checked = answers[question.id] === value;
    radio.disabled = locked;
    radio.addEventListener("change", () => setAnswer(question.id, value));
    const text = el("label", "form-check-label", label);
    text.htmlFor = radio.id;
    row.append(radio, text);
    group.append(row);
  });
  return group;
}

// fitHeight(box) -> the box is as tall as its text (never smaller than its rows), so nothing needs scrolling
function fitHeight(box) {
  box.style.height = "auto";
  box.style.height = `${box.scrollHeight + 2}px`; // + the border
}

const BLANK_MIN_WIDTH = 8; // characters: how wide an empty blank is

// growBlank(input) -> the blank is as wide as its text (at least BLANK_MIN_WIDTH characters), so a long
// answer is never hidden. The page's max-width: 100% keeps it inside the screen.
function growBlank(input) {
  input.style.width = `${Math.max(BLANK_MIN_WIDTH, input.value.length + 2)}ch`;
}

function questionItem(question, locked) {
  const item = el("li", "answer-question mb-4");
  const points = el("span", "badge rounded-pill bg-body-secondary text-body-secondary fw-normal ms-1", question.points === 1 ? t("1 pt") : t("{points} pts", { points: question.points }));

  if (question.type === "fill_blank") {
    // The sentence with a text box for each ___.
    const sentence = el("div", "fw-medium lh-lg");
    const value = Array.isArray(answers[question.id]) ? [...answers[question.id]]
      : Array(question.blanks).fill("");
    question.prompt.split(BLANK).forEach((part, index) => {
      if (index > 0) {
        const blank = el("input", "form-control form-control-sm blank-input mx-1");
        blank.value = value[index - 1] || "";
        growBlank(blank);
        blank.disabled = locked;
        blank.maxLength = 200;
        blank.setAttribute("aria-label", t("Blank {number}", { number: index }));
        blank.addEventListener("input", () => {
          growBlank(blank);
          value[index - 1] = blank.value;
          setAnswer(question.id, [...value]);
        });
        sentence.append(blank);
      }
      sentence.append(el("span", "preserve-lines", part));
    });
    sentence.append(points);
    item.append(sentence);
    return item;
  }

  const prompt = el("div", "preserve-lines fw-medium", question.prompt);
  prompt.append(points);
  item.append(prompt);

  if (question.type === "matching") {
    item.append(matchingQuestion(question, locked));
  } else if (question.type === "multiple_choice") {
    item.append(choiceQuestion(question,
      question.choices.map((choice, index) => [index, `${LETTERS[index]}. ${choice}`]), locked));
  } else if (question.type === "true_false") {
    item.append(choiceQuestion(question, [[true, t("True")], [false, t("False")]], locked));
  } else {
    const short = question.type === "short_answer";
    // Identification is a box too, so a long answer wraps and can be read back while typing. It is one line
    // of text: Enter does nothing, and pasted line breaks become spaces.
    const input = el("textarea", "form-control mt-2");
    input.value = answers[question.id] || "";
    input.disabled = locked;
    input.maxLength = short ? 5000 : 200;
    input.placeholder = short ? t("Write your answer here...") : t("Your answer");
    input.setAttribute("aria-label", t("Your answer"));
    input.rows = short ? 4 : 2;
    if (!short) {
      input.addEventListener("keydown", (event) => {
        if (event.key === "Enter") event.preventDefault();
      });
    }
    input.addEventListener("input", () => {
      if (!short) {
        input.value = input.value.replace(/\s*\n\s*/g, " ");
        fitHeight(input);
      }
      setAnswer(question.id, input.value);
    });
    if (!short) setTimeout(() => fitHeight(input)); // after it is on the page, so the size can be measured
    item.append(input);
  }
  return item;
}

// A matching question: Column B as chips, Column A as rows with a slot. Tap a chip and then the row it
// matches (or the row first), or drag a chip onto a row. The answer is the same list of choice numbers as ever,
// so saving, checking and the teacher's view did not change.
// matchingQuestion(question, false) -> the whole question body; matchingQuestion(question, true) is read-only
function matchingQuestion(question, locked) {
  const value = Array.isArray(answers[question.id]) ? [...answers[question.id]]
    : Array(question.items.length).fill(null);
  let pickedChoice = null; // a chip the student tapped and has not placed yet
  let pickedItem = null;   // a row the student tapped and has not filled yet
  const box = el("div", "mt-2");

  // Put choice `choice` in row `index`, or empty the row when choice is null.
  const place = (index, choice) => {
    value[index] = choice;
    pickedChoice = null;
    pickedItem = null;
    setAnswer(question.id, [...value]);
    draw();
  };
  const tapChoice = (choice) => {
    if (pickedItem !== null) return place(pickedItem, choice);
    pickedChoice = pickedChoice === choice ? null : choice;
    draw();
  };
  const tapItem = (index) => {
    if (pickedChoice !== null) return place(index, pickedChoice);
    pickedItem = pickedItem === index ? null : index;
    draw();
  };

  function draw() {
    const bank = el("div", "d-flex flex-wrap gap-2 mb-3");
    question.choices.forEach((choice, index) => {
      const used = value.includes(index);
      const chip = el(locked ? "span" : "button",
        `match-chip${used ? " is-used" : ""}${pickedChoice === index ? " is-picked" : ""}`,
        `${LETTERS[index]}. ${choice}`);
      if (!locked) {
        chip.type = "button";
        chip.draggable = true;
        chip.setAttribute("aria-pressed", String(pickedChoice === index));
        chip.addEventListener("click", () => tapChoice(index));
        chip.addEventListener("dragstart", (event) => event.dataTransfer.setData("text/plain", String(index)));
      }
      bank.append(chip);
    });

    const rows = question.items.map((text, index) => {
      const row = el("div", "match-row d-flex flex-column flex-md-row align-items-md-center gap-2 mb-2");
      const label = el("span", "preserve-lines flex-grow-1", `${index + 1}. ${text}`);
      const filled = value[index] !== null && value[index] !== undefined;
      const slot = el(locked ? "span" : "button",
        `match-slot${filled ? " is-filled" : ""}${pickedItem === index ? " is-picked" : ""}`,
        filled ? `${LETTERS[value[index]]}. ${question.choices[value[index]]}` : t("Tap to choose"));
      row.append(label, slot);
      if (!locked) {
        slot.type = "button";
        slot.setAttribute("aria-label", t("Answer for item {number}", { number: index + 1 }));
        slot.addEventListener("click", () => tapItem(index));
        if (filled) {
          const clear = el("button", "btn btn-sm btn-outline-secondary bi bi-x-lg");
          clear.type = "button";
          clear.setAttribute("aria-label", t("Clear item {number}", { number: index + 1 }));
          clear.addEventListener("click", () => place(index, null));
          row.append(clear);
        }
        row.addEventListener("dragover", (event) => {
          event.preventDefault(); // without this the browser refuses the drop
          row.classList.add("is-over");
        });
        row.addEventListener("dragleave", () => row.classList.remove("is-over"));
        row.addEventListener("drop", (event) => {
          event.preventDefault();
          const choice = Number(event.dataTransfer.getData("text/plain"));
          if (Number.isInteger(choice) && choice >= 0 && choice < question.choices.length) place(index, choice);
        });
      }
      return row;
    });

    const parts = [];
    if (!locked) parts.push(el("div", "text-body-secondary small mb-2",
      t("Tap a choice, then tap the item it matches. You can also drag a choice onto an item.")));
    parts.push(el("div", "fw-semibold small mb-1", t("Choices")), bank, ...rows);
    box.replaceChildren(...parts);
  }

  draw();
  return box;
}

// --- The sheet ------------------------------------------------------------------------

function sectionBlock(section, locked) {
  if (section.kind === "text") {
    const block = el("section");
    if (section.title) block.append(el("h2", "h5", section.title));
    if (section.description) {
      const text = el("div", "preserve-lines");
      showDescription(text, section);
      block.append(text);
    }
    return block;
  }

  const card = el("section", "card");
  const body = el("div", "card-body");
  const header = el("div", "d-flex justify-content-between align-items-start gap-2");
  header.append(el("h2", "h5", section.title || t("Activity")));
  // Section scores only on the submitted (read-only) sheet, not while trying again.
  const score = activity.submitted_at && activity.score && activity.score.sections[section.id];
  if (score) {
    const text = `${score.earned} / ${score.possible - score.pending}` +
      (score.pending ? ` ${t("(+{pending} to check)", { pending: score.pending })}` : "");
    header.append(el("span", "badge text-bg-success text-nowrap", text));
  }
  body.append(header);
  if (section.description) {
    // Directions stand out from the questions with a side line, easier to read than slanted text.
    const text = el("div", "preserve-lines border-start border-3 ps-3 py-1 my-3 text-body-secondary");
    showDescription(text, section);
    body.append(text);
  }
  const list = el("ol", "answer-list mb-0 ps-3");
  section.questions.forEach((question) => {
    const item = questionItem(question, locked);
    // The teacher's remark on this question (sent only after the scores are released).
    const remark = locked && activity.feedback && activity.feedback[question.id];
    if (remark) {
      const box = el("div", "alert alert-info py-2 px-3 mt-2 mb-0 small preserve-lines");
      box.append(el("strong", "", t("Teacher's remark: ")), remark);
      item.append(box);
    }
    list.append(item);
  });
  body.append(list);
  card.append(body);
  return card;
}

// "Attempt 2 of 3", "Attempt 2 (unlimited)"
function attemptText() {
  return activity.max_attempts === null
    ? t("Attempt {attempt} (no limit)", { attempt: activity.attempt })
    : t("Attempt {attempt} of {max}", { attempt: activity.attempt, max: activity.max_attempts });
}

function scoreText(total) {
  return t("{earned} / {possible} points", { earned: total.earned, possible: total.possible - total.pending });
}

function showResult() {
  const card = document.getElementById("result-card");
  const banner = document.getElementById("retry-banner");
  // Working on another attempt: remind them of the score that counts now.
  banner.classList.toggle("d-none", Boolean(activity.submitted_at) || !activity.score);
  if (!activity.submitted_at && activity.score) {
    banner.textContent = t("{attempt}. Your last submitted score: {score}. Submitting again replaces it — your latest submission counts.",
      { attempt: attemptText(), score: scoreText(activity.score.total) });
  }
  if (!activity.submitted_at) {
    card.classList.add("d-none");
    return;
  }
  card.classList.remove("d-none");
  const total = activity.score && activity.score.total;
  // The score stays hidden until the teacher releases the scores.
  document.getElementById("result-label").textContent = total ? t("Your score") : t("Submitted");
  document.getElementById("result-score").textContent = total ? scoreText(total) : t("Score not released yet");
  document.getElementById("result-note").textContent = !total
    ? t("Your teacher will show the scores when everyone is done.")
    : activity.paper
      ? t("Scored by your teacher from your paper.") + (activity.note ? ` ${activity.note}` : "")
      : total.pending
        ? (total.pending === 1
          ? t("1 more point from short answers: waiting for your teacher to check.")
          : t("{count} more points from short answers: waiting for your teacher to check.", { count: total.pending }))
        : t("Everything is checked.");
  document.getElementById("result-late").classList.toggle("d-none", !activity.late);
  // The ring only shows once the score is released; it is empty before.
  const checkable = total ? total.possible - total.pending : 0;
  document.getElementById("result-ring").replaceChildren(...(checkable > 0 ? [scoreRing(total.earned, checkable)] : []));

  const triesLeft = activity.max_attempts === null ? null : activity.max_attempts - activity.attempt;
  document.getElementById("result-attempts").textContent = activity.max_attempts === 1 ? ""
    : activity.can_retry
      ? (triesLeft === null ? t("{attempt} · you can try again", { attempt: attemptText() })
        : triesLeft === 1 ? t("{attempt} · 1 try left", { attempt: attemptText() })
        : t("{attempt} · {count} tries left", { attempt: attemptText(), count: triesLeft }))
      : t("{attempt} · no tries left", { attempt: attemptText() });
  document.getElementById("retry-button").classList.toggle("d-none", !activity.can_retry);
}

// answerPages([text, activity A, text, activity B, text]) -> [{sections: [text, A], part: A},
// {sections: [text, B, text], part: B}]: each activity section (a part) is a page with the text sections before it,
// so the reading sits above its questions. Text after the last part goes on its page; a sheet with no part is one page.
function answerPages(sections) {
  const result = [];
  let waiting = [];
  sections.forEach((section) => {
    waiting.push(section);
    if (section.kind === "activity") {
      result.push({ sections: waiting, part: section });
      waiting = [];
    }
  });
  if (waiting.length && result.length) result[result.length - 1].sections.push(...waiting);
  else if (waiting.length) result.push({ sections: waiting, part: null });
  return result;
}

function isPageDone(page) {
  return Boolean(page.part) && activity.done_sections.includes(page.part.id);
}

// The page being answered: the first part not done yet (the last page when every part is done).
function openPageIndex() {
  const index = pages.findIndex((page) => !isPageDone(page));
  return index === -1 ? pages.length - 1 : index;
}

// Fits every answer box on screen to its text.
function fitTextareas() {
  document.querySelectorAll("#sections textarea").forEach((textarea) => {
    textarea.style.height = "auto";
    textarea.style.height = `${Math.max(textarea.scrollHeight + 2, 100)}px`;
  });
}

// Draws one page while answering. A page done is read-only; the student can go back to it but not past the
// page being answered. Mark as done is on every page but the last, which has Submit.
function showPage(index) {
  pageIndex = index;
  const page = pages[index];
  const done = isPageDone(page);
  const last = index === pages.length - 1;
  document.getElementById("sections").replaceChildren(...page.sections.map((section) => sectionBlock(section, done)));
  fitTextareas();
  document.getElementById("part-done-note").classList.toggle("d-none", !done);
  document.getElementById("part-nav").classList.toggle("d-none", pages.length < 2);
  document.getElementById("part-count").textContent = t("Part {number} of {count}", { number: index + 1, count: pages.length });
  document.getElementById("previous-part").disabled = index === 0;
  document.getElementById("next-part").disabled = index >= openPageIndex();
  document.getElementById("done-button").classList.toggle("d-none", done || last);
  document.getElementById("submit-button").classList.toggle("d-none", !last);
  showProgress();
}

document.getElementById("previous-part").addEventListener("click", () => {
  showPage(pageIndex - 1);
  window.scrollTo({ top: 0 });
});
document.getElementById("next-part").addEventListener("click", () => {
  showPage(pageIndex + 1);
  window.scrollTo({ top: 0 });
});

function render() {
  // Read-only once submitted, and also when the teacher closed it (even for a student who never started).
  const locked = Boolean(activity.submitted_at) || activity.closed;
  document.title = `${activity.title} · MyGuro`;
  document.getElementById("activity-title").textContent = activity.title;
  document.getElementById("activity-details").textContent =
    [activity.subject, activity.class_name, activity.teacher].filter(Boolean).join(" · ");
  document.getElementById("activity-due").textContent = activity.due_date
    ? t("Due {day}", { day: formatDay(activity.due_date) }) : "";

  document.getElementById("closed-banner").classList.toggle("d-none", !activity.closed);
  document.getElementById("reopened-banner").classList.toggle("d-none", locked || !activity.reopened);
  showResult();
  // A paper score has no answers here: show the sheet only for reference, collapsed.
  const sectionsArea = document.getElementById("sections");
  sectionsArea.classList.toggle("d-none", locked && activity.paper);
  // Answers come back only after the teacher releases the scores.
  document.getElementById("answers-hidden-note").classList.toggle(
    "d-none", !locked || activity.paper || activity.scores_released);
  // Read-only (submitted or closed): the whole sheet on one page, to review. Answering: one part per page.
  pages = locked ? [] : answerPages(activity.sections);
  if (locked) {
    sectionsArea.replaceChildren(...activity.sections.map((section) => sectionBlock(section, locked)));
    fitTextareas();
    document.getElementById("part-done-note").classList.add("d-none");
    document.getElementById("part-nav").classList.add("d-none");
  } else {
    showPage(openPageIndex());
  }

  // The bottom bar is only for answering.
  const hasQuestions = allQuestions().length > 0;
  document.getElementById("answer-bar").classList.toggle("d-none", locked || !hasQuestions);
  if (!locked) {
    showProgress();
    saveStatus.textContent = Object.keys(answers).length ? t("All answers saved") : "";
  }
}

async function loadActivity() {
  try {
    const response = await apiFetch(`/api/my-activities/${assignmentId}`);
    if (!response) return;
    if (response.status === 404) {
      window.location.href = "/my-activities";
      return;
    }
    if (!response.ok) {
      showError("answer-error", t("Could not load the activity."));
      return;
    }
    activity = (await response.json()).activity;
    answers = activity.answers;
    render();
  } catch {
    showError("answer-error", t("Cannot reach the server. Check your connection."));
  }
}

// --- Mark a part as done -----------------------------------------------------------------

document.getElementById("done-button").addEventListener("click", () => {
  const unanswered = unansweredCount(pages[pageIndex].part.questions);
  const warning = document.getElementById("done-warning");
  warning.textContent = unanswered === 1 ? t("1 question in this part has no answer yet.")
    : t("{count} questions in this part have no answer yet.", { count: unanswered });
  warning.classList.toggle("d-none", !unanswered);
  doneModal.show();
});

// Sends the part's last answers with the mark, so nothing typed just before is lost, then opens the next page.
document.getElementById("confirm-done-button").addEventListener("click", async (event) => {
  const stopLoading = startLoading(event.currentTarget);
  if (!stopLoading) return;
  hideError("answer-error");
  clearTimeout(saveTimer);
  if (saving) await saving;
  const part = pages[pageIndex].part;
  const sending = {};
  for (const question of part.questions) {
    sending[question.id] = isAnswered(answers[question.id]) ? answers[question.id] : null;
  }
  try {
    const response = await apiFetch(`/api/my-activities/${assignmentId}/sections/${part.id}/done`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ answers: sending }),
    });
    if (!response) return;
    const data = await response.json();
    doneModal.hide();
    if (!response.ok) {
      showError("answer-error", data.error || t("Could not mark the part as done."));
      window.scrollTo({ top: 0 });
      return;
    }
    // Only this page could be changed, and its answers were just sent with the mark.
    changedIds = new Set();
    activity = data.activity;
    answers = activity.answers;
    render();
    saveStatus.textContent = savedText();
    window.scrollTo({ top: 0, behavior: "smooth" });
  } catch {
    doneModal.hide();
    showError("answer-error", t("Cannot reach the server. Your answers are kept here; try again."));
  } finally {
    stopLoading();
  }
});

// --- Submit -----------------------------------------------------------------------------

document.getElementById("submit-button").addEventListener("click", () => {
  const unanswered = allQuestions().filter((question) => !isAnswered(answers[question.id])).length;
  const warning = document.getElementById("submit-warning");
  document.getElementById("submit-late").classList.toggle("d-none", !activity.reopened);
  const triesAfter = activity.max_attempts === null ? null : activity.max_attempts - activity.attempt;
  document.getElementById("submit-note").textContent = triesAfter === 0
    ? t("This is your last try: you can't change your answers after submitting.")
    : triesAfter === null ? t("After submitting you can still try again (no limit); your latest submission counts.")
    : triesAfter === 1 ? t("After submitting you can still try again (1 more try); your latest submission counts.")
    : t("After submitting you can still try again ({count} more tries); your latest submission counts.", { count: triesAfter });
  warning.textContent = unanswered
    ? (unanswered === 1 ? t("1 question has no answer yet.") : t("{count} questions have no answer yet.", { count: unanswered })) : "";
  warning.classList.toggle("d-none", !unanswered);
  submitModal.show();
});

document.getElementById("confirm-submit-button").addEventListener("click", async (event) => {
  const stopLoading = startLoading(event.currentTarget);
  if (!stopLoading) return;
  hideError("answer-error");
  clearTimeout(saveTimer);
  if (saving) await saving;
  const sending = {};
  for (const question of allQuestions()) {
    sending[question.id] = isAnswered(answers[question.id]) ? answers[question.id] : null;
  }
  try {
    const response = await apiFetch(`/api/my-activities/${assignmentId}/submit`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ answers: sending }),
    });
    if (!response) return;
    const data = await response.json();
    submitModal.hide();
    if (!response.ok) {
      showError("answer-error", data.error || t("Could not submit."));
      window.scrollTo({ top: 0 });
      return;
    }
    changedIds = new Set();
    activity = data.activity;
    answers = activity.answers;
    render();
    window.scrollTo({ top: 0, behavior: "smooth" });
    // A small celebration, only when the score is shown (the teacher released it).
    if (activity.score && activity.score.total) {
      document.getElementById("result-card").classList.add("result-pop");
      confetti();
    }
  } catch {
    submitModal.hide();
    showError("answer-error", t("Cannot reach the server. Your answers are kept here; try again."));
  } finally {
    stopLoading();
  }
});

// --- Try again ---------------------------------------------------------------------------

document.getElementById("retry-button").addEventListener("click", async (event) => {
  const stopLoading = startLoading(event.currentTarget);
  if (!stopLoading) return;
  hideError("answer-error");
  try {
    const response = await apiFetch(`/api/my-activities/${assignmentId}/retry`, { method: "POST" });
    if (!response) return;
    const data = await response.json();
    if (!response.ok) {
      showError("answer-error", data.error || t("Could not start again."));
      return;
    }
    if (data.activity.game_seconds) {
      window.location.href = `/play/${assignmentId}`; // a game is played again on its game page
      return;
    }
    activity = data.activity;
    answers = activity.answers;
    render();
    window.scrollTo({ top: 0, behavior: "smooth" });
  } catch {
    showError("answer-error", t("Cannot reach the server. Check your connection."));
  } finally {
    stopLoading();
  }
});

loadActivity();
