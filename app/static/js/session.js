// An unattended session ends on the server. This warns first, and keeps the session open while someone is here.
(() => {
  const PING = 60000, WARN = 120000;
  let deadline = Infinity, absolute = false, pinged = Date.now(), asking = false, over = false, told = false, dialog, wait = 5000, next = 0;
  const left = () => deadline - Date.now();

  async function ask(active) {
    if (asking || over) return;
    asking = true;
    try {
      const response = await fetch('/session', active ? {method:'POST', headers:{'X-Active':'1'}} : {});
      if (response.status === 401) return end();
      if (!response.ok) return;
      const state = await response.json();
      deadline = Date.now() + state.remaining * 1000;
      absolute = state.absolute;
      if (active) pinged = Date.now();
      if (dialog?.open && left() > WARN) dialog.close();
    } catch { /* Offline. The next check tries again, and the server decides in the end. */ }
    finally { asking = false; }
  }

  function build() {
    dialog = document.createElement('dialog');
    dialog.className = 'session-dialog';
    dialog.setAttribute('aria-labelledby', 'session-heading');
    dialog.innerHTML = '<h2 id="session-heading"></h2><p id="session-text"></p><p id="session-count" aria-live="off"></p>' +
      '<div class="dialog-actions"><button type="button" class="button"></button><a class="button secondary" href="/login?ended=idle">Log In</a></div>';
    // The absolute limit cannot be extended, so it is said once and then left alone.
    const answer = () => { dialog.close(); if (over) return; if (absolute) told = true; else ask(true); };
    dialog.querySelector('button').onclick = answer;
    dialog.addEventListener('cancel', event => { event.preventDefault(); answer(); });
    document.body.append(dialog);
  }
  function show(heading, text, button, login) {
    if (!dialog) build();
    dialog.querySelector('h2').textContent = heading;
    dialog.querySelector('#session-text').textContent = text;
    dialog.querySelector('button').textContent = button;
    dialog.querySelector('a').hidden = !login;
    if (!dialog.open) dialog.showModal();
  }

  function end() {
    over = true;
    clearInterval(timer);
    // A page with typing that was never saved stays open so that it can be copied.
    if (document.dispatchEvent(new CustomEvent('session:ended', {cancelable:true}))) return location.replace('/login?ended=idle');
    show('You have been logged out', 'Saved work is safe. Some typing on this page was not saved. Copy it before you log in again.', 'Stay on This Page', true);
    dialog.querySelector('#session-count').textContent = '';
  }

  let warned = 0;
  async function check() {
    if (over) return;
    if (deadline === Infinity) {
      // The first answer has not arrived. Ask again, less and less often while the server is down.
      if (Date.now() < next) return;
      next = Date.now() + wait;
      wait = Math.min(60000, wait * 3);
      return ask();
    }
    if (left() > WARN) return;
    // Another tab may have been busy, so ask before interrupting. While the warning is open, look every few seconds.
    if (Date.now() - warned > 5000) { warned = Date.now(); await ask(); }
    if (over || left() > WARN || absolute && told) return;
    const seconds = Math.max(0, Math.ceil(left() / 1000));
    if (!dialog?.open) show(absolute ? 'Time to log in again' : 'Are you still there?',
      absolute ? 'For security, everyone logs in again after a while. Save your work now, then log in again.'
        : 'You will be logged out soon to keep this account private. Saved work is safe.',
      absolute ? 'Continue for Now' : 'Stay Logged In', false);
    dialog.querySelector('#session-count').textContent = seconds >= 60
      ? 'About ' + Math.ceil(seconds / 60) + ' minute' + (seconds > 60 ? 's' : '') + ' left' : seconds + ' seconds left';
  }

  function active() {
    // Once the warning is showing, only its button counts, so a knocked mouse does not answer for someone who has left.
    if (over || dialog?.open || Date.now() - pinged < PING) return;
    pinged = Date.now();
    ask(true);
  }
  for (const name of ['pointerdown','keydown','input','wheel','touchstart','session:active'])
    document.addEventListener(name, active, {passive:true, capture:true});
  document.addEventListener('visibilitychange', () => { if (!document.hidden) check(); });
  const timer = setInterval(check, 1000);
  check();
})();
