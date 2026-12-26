(() => {
  const byId = id => document.getElementById(id);
  const search = byId('topic-search');
  if (search) {
    const decks = [...document.querySelectorAll('.decks article')];
    search.addEventListener('input', () => {
      const query = search.value.trim().toLowerCase();
      let count = 0;
      for (const deck of decks) {
        deck.hidden = !deck.querySelector('h3').textContent.toLowerCase().includes(query);
        if (!deck.hidden) count++;
      }
      byId('set-count').textContent = count;
      byId('no-sets').hidden = count !== 0;
      for (const group of document.querySelectorAll('.deck-group')) group.hidden = !group.querySelector('article:not([hidden])');
    });
    return;
  }

  const cards = new Map(JSON.parse(byId('deck').textContent).map(card => [card.id, card]));
  const {deck, version} = document.body.dataset;
  const key = 'study:' + deck;
  const button = byId('flashcard');
  const previous = byId('flash-previous');
  const next = byId('flash-next');
  const shuffle = byId('shuffle');
  const complete = byId('complete');
  const ratings = {again: byId('again'), got: byId('got')};
  const fresh = (order = [...cards.keys()], practice = false) =>
    ({version, order, practice, index: 0, ratings: {}, done: false});

  function resume() {
    try {
      const saved = JSON.parse(sessionStorage.getItem(key));
      if (saved?.version !== version) return fresh();
      const {order, index, ratings, practice, done} = saved;
      if (Array.isArray(order) && order.length && order.length === new Set(order).size &&
          order.every(id => cards.has(id)) && (practice || order.length === cards.size) &&
          typeof practice === 'boolean' && typeof done === 'boolean' &&
          Number.isInteger(index) && index >= 0 && index < order.length &&
          typeof ratings === 'object' && !Array.isArray(ratings) &&
          Object.entries(ratings).every(([id, value]) => order.includes(id) && ['again','got'].includes(value))) {
        return saved;
      }
    } catch { /* Storage can be unavailable or contain invalid JSON. */ }
    return fresh();
  }

  const sync = byId('sync') && JSON.parse(byId('sync').textContent);
  let state = sync ? sync.state || fresh() : resume();
  // True once someone has reached the end of a round and still has cards to rate.
  let reachedEnd = false;
  let timer, sending = false, failing = false, closed = false;
  const unsent = [];

  function persist(newRound = false) {
    clearTimeout(timer);
    const snapshot = JSON.parse(JSON.stringify(state));
    // Each save holds the whole round, so a waiting one is replaced by the latest.
    if (!newRound && unsent.length > Number(sending)) unsent.at(-1).state = snapshot;
    else unsent.push({state:snapshot, new:newRound});
    send();
  }
  async function send(unattended = false) {
    if (sending || closed || !unsent.length) return;
    sending = true;
    const note = byId('sync-status');
    try {
      while (unsent.length) {
        note.textContent = 'Saving…';
        const response = await fetch(sync.url, {
          method:'POST', keepalive:true,
          // A retry by itself does not mean that anyone is still here.
          headers:{'Content-Type':'application/json', 'X-CSRFToken':byId('sync').dataset.csrf, ...(unattended && {'X-Background':'1'})},
          body:JSON.stringify({...unsent[0], id:sync.id, revision:sync.revision})
        });
        // A refused save cannot succeed later. A lost connection or a busy server can.
        closed = response.redirected || response.status < 500 && !response.ok && response.status !== 429;
        if (closed || !response.ok) throw Error();
        Object.assign(sync, await response.json());
        unsent.shift();
      }
      failing = false;
      note.textContent = 'Self-ratings saved to your account.';
    } catch {
      failing = true;
      note.textContent = closed ? 'Changes could not be saved. Refresh to check your latest round. You may need to log in again.'
        : 'Not saved yet. We will keep trying while this page is open.';
      if (!closed) setTimeout(send, 5000, true);
    } finally { sending = false; }
  }
  window.addEventListener('online', () => send(true));
  document.addEventListener('session:ended', event => { if (failing) event.preventDefault(); });
  window.addEventListener('beforeunload', event => { if (failing && !closed) event.preventDefault(); });
  window.addEventListener('pagehide', () => { if (sync && timer && !state.done) persist(); });
  let revealed = false;
  const current = () => state.order[state.index];
  const unrated = () => state.order.filter(id => !state.ratings[id]);
  const difficult = () => state.order.filter(id => state.ratings[id] === 'again');
  function flip(show) {
    revealed = show;
    button.setAttribute('aria-pressed', String(show));
    button.children[0].setAttribute('aria-hidden', String(show));
    button.children[1].setAttribute('aria-hidden', String(!show));
    for (const [rating, control] of Object.entries(ratings)) {
      control.disabled = !show;
      control.setAttribute('aria-pressed', String(state.ratings[current()] === rating));
    }
    byId('announcement').textContent = button.children[Number(show)].innerText;
  }

  function render(focus = true, save = 'position') {
    const {order, index, done, practice} = state;
    const rated = Object.keys(state.ratings).length;
    const needs = difficult().length;
    const total = order.length;
    byId('position').textContent = (practice ? 'Practice round, ' : '') +
      (done ? practice ? 'complete' : 'Round complete' : `${practice ? 'card' : 'Card'} ${index + 1} of ${total}`);
    byId('reviewed').textContent = `${rated} of ${total} reviewed`;
    byId('flash-progress').max = total;
    byId('flash-progress').value = rated;
    byId('stones').replaceChildren(...order.map((id, i) => {
      const stone = document.createElement('i');
      stone.className = (state.ratings[id] || '') + (!done && i === index ? ' here' : '');
      return stone;
    }));
    byId('known').textContent = rated - needs;
    byId('practice').textContent = needs;
    byId('unrated').textContent = total - rated;
    byId('round').hidden = byId('restart').hidden = done;
    complete.hidden = !done;
    const open = unrated();
    // Skipping is fine, but a round is finished only when every card has a rating.
    byId('next-unrated').hidden = done || !open.length || open.length === 1 && open[0] === current();
    const reminder = byId('round-note');
    reminder.hidden = done || !reachedEnd || !open.length;
    if (!reminder.hidden) reminder.textContent = open.length === 1 && open[0] === current()
      ? 'This is the last card without a rating. Turn it over and rate it to finish the round.'
      : `${open.length} card${open.length === 1 ? ' still needs' : 's still need'} a rating before this round is finished.`;
    shuffle.disabled = done || total === 1;
    if (done) {
      byId('summary').textContent = `You rated ${rated} of ${total} cards. ` +
        (rated < total ? 'Study again to rate the rest.' : 'Keep building your memory.');
      byId('difficult').hidden = !needs;
      byId('repeat').hidden = false;
      if (focus) complete.querySelector('h2').focus();
    } else {
      const card = cards.get(current());
      for (const field of ['question','answer','explanation','example']) {
        byId(field).textContent = card[field] || '';
      }
      previous.disabled = index === 0;
      flip(false);
      if (focus) button.focus({preventScroll: true});
    }
    if (sync) {
      Object.assign(sync.overall, state.ratings);
      const values = Object.values(sync.overall);
      const again = values.filter(v => v === 'again').length;
      byId('overall').textContent = 'Whole set: ' + values.length + ' of ' + cards.size +
        ' rated, ' + again + ' Needs Practice';
      // A first full round already shows these numbers above.
      byId('overall').hidden = !practice && values.length === rated && again === needs;
      {
        byId('weak').disabled = !values.includes('again');
        byId('unrated-round').disabled = values.length === cards.size;
      }
      clearTimeout(timer);
      timer = null;
      if (focus && (save !== 'position' || done)) persist(save === 'new');
      else if (focus) timer = setTimeout(() => { timer = null; persist(); }, 600);
      return;
    }
    try {
      sessionStorage.setItem(key, JSON.stringify(state));
    } catch {
      document.querySelector('.guest-note').textContent = 'Storage is unavailable. Your ratings will reset when this page closes or refreshes.';
    }
  }

  // Go to the next card without a rating, starting again from the first. With none left, the round is finished.
  function toUnrated(save) {
    const open = unrated();
    const later = open.find(id => state.order.indexOf(id) > state.index);
    if (!open.length) state.done = true;
    else state.index = state.order.indexOf(later || open[0]);
    reachedEnd ||= !later;
    render(true, save);
  }
  button.onclick = () => flip(!revealed);
  previous.onclick = () => { if (state.index > 0) { state.index--; render(); } };
  next.onclick = () => {
    if (state.index + 1 === state.order.length) return toUnrated('position');
    state.index++;
    render();
  };
  byId('next-unrated').onclick = () => toUnrated('position');
  for (const [rating, control] of Object.entries(ratings)) {
    control.onclick = () => {
      if (!revealed) return;
      state.ratings[current()] = rating;
      toUnrated('rating');
    };
  }
  shuffle.onclick = () => {
    const order = state.order;
    for (let i = order.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [order[i], order[j]] = [order[j], order[i]];
    }
    state.index = 0;
    render();
  };
  function start(order) { reachedEnd = false; state = fresh(order, !!order); render(true, 'new'); }
  byId('restart').onclick = byId('repeat').onclick = () => start();
  byId('difficult').onclick = () => start(difficult());
  if (sync) {
    byId('weak').onclick = () => start([...cards.keys()].filter(k => sync.overall[k] === 'again'));
    byId('unrated-round').onclick = () => start([...cards.keys()].filter(k => !sync.overall[k]));
  }
  document.addEventListener('keydown', event => {
    if (state.done || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey ||
        (event.target !== document.body && event.target !== button)) return;
    const action = {ArrowLeft: previous, ArrowRight: next, ' ': button}[event.key];
    if (!action) return;
    event.preventDefault();
    if (!event.repeat) action.click();
  });
  render(false);
  if (sync && ['#weak','#again'].includes(location.hash)) {
    const focus = location.hash === '#weak';
    history.replaceState(null, '', location.pathname + location.search);
    if (focus && !byId('weak').disabled) byId('weak').click();
    else if (state.done) start();
  }
})();
