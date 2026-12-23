const startForm = document.querySelector("#start-test");
const startButton = startForm.querySelector("button");
const startStatus = document.querySelector("#start-status");
const startLabel = startButton.innerHTML;

startForm.addEventListener("submit", (event) => {
  if (startButton.disabled) {
    event.preventDefault();
    return;
  }
  startButton.disabled = true;
  startButton.setAttribute("aria-busy", "true");
  startStatus.textContent = "Starting test...";
  startButton.textContent = "Starting test...";
});

window.addEventListener("pageshow", (event) => {
  if (!event.persisted || !startButton.disabled) return;
  startButton.disabled = false;
  startButton.removeAttribute("aria-busy");
  startStatus.textContent = "";
  startButton.innerHTML = startLabel;
});
