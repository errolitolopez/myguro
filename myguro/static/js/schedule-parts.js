// Schedule page (admin): the parts open and close from their titles, and this browser remembers which are closed.

// Only in <main>: the windows have a "More options" that opens the same way but is not a part of the page
const CLOSED_PARTS_KEY = "myguro-schedule-closed";
const partToggles = [...document.querySelectorAll("main .part-toggle")];
const partOf = (toggle) => document.querySelector(toggle.dataset.bsTarget);
const isPartOpen = (toggle) => toggle.getAttribute("aria-expanded") === "true";

// The ids of the closed parts; none when nothing is saved or the browser blocks storage
function savedClosedParts() {
  try {
    const saved = JSON.parse(localStorage.getItem(CLOSED_PARTS_KEY));
    return Array.isArray(saved) ? saved : [];
  } catch {
    return [];
  }
}

// After a part opened or closed: remember it, and say what the "all" button does next
function partsChanged() {
  const open = partToggles.filter(isPartOpen);
  const button = document.getElementById("parts-all");
  button.textContent = ` ${open.length ? t("Close all") : t("Open all")}`;
  button.classList.toggle("bi-arrows-collapse", open.length > 0);
  button.classList.toggle("bi-arrows-expand", !open.length);
  try {
    localStorage.setItem(CLOSED_PARTS_KEY, JSON.stringify(partToggles.filter((item) => !isPartOpen(item)).map((item) => partOf(item).id)));
  } catch {
    // Storage is blocked: the parts still work, they are only open again on the next visit
  }
}

// Close the saved ones right away, without the animation
const closedParts = savedClosedParts();
partToggles.forEach((toggle) => {
  const part = partOf(toggle);
  if (closedParts.includes(part.id)) {
    part.classList.remove("show");
    toggle.classList.add("collapsed");
    toggle.setAttribute("aria-expanded", "false");
  }
  // Bootstrap has already changed aria-expanded on the title by the time these come
  ["shown.bs.collapse", "hidden.bs.collapse"].forEach((name) => part.addEventListener(name, partsChanged));
});
partsChanged();

document.getElementById("parts-all").addEventListener("click", () => {
  const close = partToggles.some(isPartOpen);
  partToggles.forEach((toggle) => {
    if (isPartOpen(toggle) === close) bootstrap.Collapse.getOrCreateInstance(partOf(toggle), { toggle: false })[close ? "hide" : "show"]();
  });
});
