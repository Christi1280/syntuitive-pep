const player = document.querySelector("#space-race-frame");
const gameContainer = document.querySelector("#game-player");
const fullscreen = document.querySelector("#game-fullscreen");
const status = document.querySelector("#fullscreen-status");

// The exported desktop player uses a fixed canvas. Fit it to the iframe
// without changing Unity's exported files or the rendering aspect ratio.
function fitDesktopPlayer() {
  const playerDocument = player.contentDocument;
  if (!playerDocument?.querySelector(".unity-desktop") ||
      playerDocument.querySelector("#academy-player-sizing")) return;
  const style = playerDocument.createElement("style");
  style.id = "academy-player-sizing";
  style.textContent = `
    #unity-container.unity-desktop { width: min(100%, 960px); }
    #unity-fullscreen-container {
      width: 100% !important;
      height: auto !important;
      aspect-ratio: 8 / 5;
    }
    #unity-fullscreen-container:fullscreen { width: 100vw !important; height: 100vh !important; }
  `;
  playerDocument.head.append(style);
}

player.addEventListener("load", fitDesktopPlayer);
fitDesktopPlayer();

if (document.fullscreenEnabled && gameContainer.requestFullscreen) {
  fullscreen.hidden = false;
  fullscreen.addEventListener("click", async () => {
    status.textContent = "";
    try {
      await gameContainer.requestFullscreen();
    } catch {
      status.textContent = "Fullscreen is unavailable in this browser.";
    }
  });
}
