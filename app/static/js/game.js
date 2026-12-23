const player = document.querySelector("#space-race-frame");
const gameContainer = document.querySelector("#game-player");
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
  if (player.dataset.src) style.textContent += '#unity-footer { color:white; background:#f2f3fa; } #unity-build-title { color:#141a36; }';
  playerDocument.head.append(style);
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
      if (loaded || Date.now() - start > 90000) {
        clearInterval(check);
        status.textContent = loaded ? '' : 'The game is taking longer than expected. Check your connection and reload to try again.';
      }
    }, 500);
  }
}
