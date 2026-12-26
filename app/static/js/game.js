const player = document.querySelector("#space-race-frame");
const gameContainer = document.querySelector("#game-player");
const status = document.querySelector("#fullscreen-status");

// The exported player has a fixed 960 by 600 canvas and a plain toolbar below it. Fill the
// iframe at the same 8:5 shape and move the toolbar above the game, so the fullscreen button
// is always in view. The exported files stay as they are.
const TOOLBAR = player.dataset.toolbar;

function fitDesktopPlayer() {
  const playerDocument = player.contentDocument;
  if (!playerDocument?.querySelector(".unity-desktop") ||
      playerDocument.querySelector("#academy-player-sizing")) return;
  const style = playerDocument.createElement("link");
  style.id = "academy-player-sizing";
  style.rel = "stylesheet";
  style.href = TOOLBAR;
  playerDocument.head.append(style);
  // Playing counts as being here, so the session stays open. The page cannot see events inside the iframe itself.
  for (const name of ["keydown", "pointerdown", "mousemove"])
    player.contentWindow.addEventListener(name, () => document.dispatchEvent(new Event("session:active")), {capture: true, passive: true});
  // Unity keeps every key once it has loaded. Let Tab leave the player.
  player.contentWindow.addEventListener("keydown", event => {
    if (event.key === "Tab") event.stopImmediatePropagation();
  }, true);
  const control = playerDocument.getElementById('unity-fullscreen-button');
  if (control) {
    control.tabIndex = 0;
    control.setAttribute('role','button');
    control.setAttribute('aria-label','Fullscreen');
    control.onkeydown = event => {
      if (['Enter',' '].includes(event.key)) {
        event.preventDefault();
        control.click();
      }
    };
  }
}

player.addEventListener("load", fitDesktopPlayer);
fitDesktopPlayer();

let supported = true;
if (player.dataset.src) {
  const mobile = matchMedia('(pointer: coarse) and (hover: none)').matches || /Android|iPhone|iPad/i.test(navigator.userAgent);
  supported = !mobile && !!document.createElement('canvas').getContext('webgl2');
  if (!supported) {
    gameContainer.hidden = true;
    status.textContent = 'This game needs a compatible desktop browser with WebGL 2, a mouse and a keyboard. Try again on a computer.';
  } else {
    player.src = player.dataset.src;
    const start = Date.now();
    // Discard the iframe browsing context, including Web Audio and Unity's render loop.
    window.addEventListener('pagehide', () => {
      clearInterval(check);
      player.remove();
    });
    window.addEventListener('pageshow', event => {
      if (event.persisted && !player.isConnected) location.reload();
    });
    const check = setInterval(() => {
      const loaded = player.contentDocument?.querySelector('#unity-fullscreen-button')?.onclick;
      if (loaded) {
        clearInterval(check);
        status.textContent = '';
      } else if (Date.now() - start > 90000) {
        status.textContent = 'Still loading. The game is a large download, so a slow connection can take several minutes.';
      }
    }, 500);
  }
}
