const menu = document.querySelector(".menu-toggle");
const controls = document.querySelector("#header-controls");
const compactHeader = window.matchMedia("(max-width: 62rem)");
const practiceNav = document.querySelector(".practice-nav");
const practiceToggle = practiceNav.querySelector("summary");

function toggleMenu(open) {
  controls.hidden = compactHeader.matches && !open;
  menu.setAttribute("aria-expanded", String(open));
  if (!open) practiceNav.open = false;
}

function updateHeader() {
  const restoreFocus = compactHeader.matches && controls.contains(document.activeElement);
  menu.hidden = !compactHeader.matches;
  toggleMenu(false);
  if (restoreFocus) menu.focus();
}

menu.addEventListener("click", () => toggleMenu(controls.hidden));
document.addEventListener("click", (event) => {
  if (!practiceNav.contains(event.target)) practiceNav.open = false;
});
document.addEventListener("keydown", (event) => {
  if (event.key !== "Escape") return;
  if (practiceNav.open) {
    const restoreFocus = practiceNav.contains(document.activeElement);
    practiceNav.open = false;
    if (restoreFocus) practiceToggle.focus();
  } else if (compactHeader.matches && !controls.hidden && event.target.closest(".site-header")) {
    toggleMenu(false);
    menu.focus();
  }
});
compactHeader.addEventListener("change", updateHeader);
updateHeader();

document.querySelectorAll("select[data-auto-submit]").forEach((selector) => {
  selector.addEventListener("change", () => selector.form.requestSubmit());
});
