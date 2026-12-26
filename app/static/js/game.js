const player = document.querySelector("#space-race-frame");
const gameContainer = document.querySelector("#game-player");
const status = document.querySelector("#fullscreen-status");

// The exported player has a fixed 960 by 600 canvas and a plain toolbar below it. Fill the
// iframe at the same 8:5 shape and move the toolbar above the game, so the fullscreen button
// is always in view. The exported files stay as they are.
const TOOLBAR = `
  @font-face { font-family: "Plus Jakarta Sans"; src: url("/static/fonts/plus-jakarta-sans-latin.woff2") format("woff2"); font-weight: 200 800; }
  body { overflow: hidden; background: #0B1128; }
  #unity-container.unity-desktop { position: static; transform: none; display: flex; flex-direction: column; width: 100%; }
  #unity-fullscreen-container { width: 100% !important; height: auto !important; aspect-ratio: 8 / 5; border-radius: 12px; overflow: hidden; }
  #unity-fullscreen-container:fullscreen { width: 100vw !important; height: 100vh !important; border-radius: 0; }
  #unity-footer { order: -1; display: flex; align-items: center; justify-content: flex-end; height: 60px; }
  #unity-logo-title-footer, #unity-build-title { display: none; }
  #unity-fullscreen-button { display: flex; align-items: center; gap: 9px; box-sizing: border-box; width: auto; height: 44px; padding: 0 16px 0 13px; border-radius: 12px; background: #24346A; color: white; font: 700 15px "Plus Jakarta Sans", arial, sans-serif; }
  #unity-fullscreen-button::before { content: ""; width: 18px; height: 18px; background: currentColor; mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 18 18' fill='none' stroke='%23000' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M11 2h5v5M7 16H2v-5M16 2l-5.500 5.500M2 16l5.500-5.500'/%3E%3C/svg%3E") center / contain no-repeat; }
  #unity-fullscreen-button::after { content: "Fullscreen"; }
  #unity-fullscreen-button:hover { background: white; color: #0B1128; }
  #unity-fullscreen-button:focus-visible { outline: 3px solid #CFB8FF; outline-offset: -3px; }
`;

function fitDesktopPlayer() {
  const playerDocument = player.contentDocument;
  if (!playerDocument?.querySelector(".unity-desktop") ||
      playerDocument.querySelector("#academy-player-sizing")) return;
  const style = playerDocument.createElement("style");
  style.id = "academy-player-sizing";
  style.textContent = TOOLBAR;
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
