(() => {
  const find = selector => document.querySelector(selector);
  const buttons = [...document.querySelectorAll('.review-nav button')];
  const panels = [...document.querySelectorAll('article[data-refs]')];
  const refs = find('.review-body aside');
  const topic = find('#topic');
  const tabs = [...document.querySelectorAll('.outcomes button')];
  let outcome = '';
  const previous = find('#previous');
  const next = find('#next');
  const nav = find('.review-nav');
  const mobile = matchMedia('(max-width: 900px)');
  const resize = () => { nav.open = !mobile.matches; };
  resize();
  mobile.addEventListener('change', resize);
  let visible, current, source, active;
  const panelFor = new Map(buttons.map((button, i) => [button, panels[i]]));
  function saveLocation() {
    const url = new URL(location.href);
    const params = {topic: topic?.value, result: outcome, question: active?.dataset.id};
    for (const [key, value] of Object.entries(params)) {
      if (value) url.searchParams.set(key, value);
      else url.searchParams.delete(key);
    }
    if (url.href !== location.href) history.pushState(null, '', url);
  }
  function show(index, focus = true, save = true) {
    current = index;
    const selected = visible[index];
    if (active !== selected) {
      if (active) {
        panelFor.get(active).hidden = true;
        active.removeAttribute('aria-current');
      }
      active = selected;
      if (active) {
        panelFor.get(active).hidden = false;
        active.setAttribute('aria-current', 'true');
      }
    }
    if (save) saveLocation();
    const panel = panelFor.get(selected);
    const ids = panel?.dataset.refs || '';
    refs.hidden = !ids;
    if (source !== ids) {
      source = ids;
      const order = ids.split(' ');
      [...refs.children].forEach((node, i) => {
        node.hidden = !order.includes(String(i));
        node.style.order = order.indexOf(String(i));
      });
      refs.scrollTop = 0;
    }
    find('#no-match').hidden = !!selected;
    find('#position').textContent = selected ? `${index + 1} of ${visible.length} questions` : 'No matches';
    previous.disabled = index <= 0;
    next.disabled = index >= visible.length - 1;
    if (focus && panel) {
      if (mobile.matches) nav.open = false;
      panel.querySelector('h2').focus({preventScroll: true});
      const card = find('.review-card');
      if (card.getBoundingClientRect().top < 0) card.scrollIntoView();
    }
  }
  function filter(question, save = true) {
    const matches = buttons.filter(b => !topic?.value || b.dataset.topics.split(' ').includes(topic.value));
    tabs.forEach(tab => {
      const count = matches.filter(b => !tab.value || tab.value === b.dataset.result).length;
      tab.querySelector('span').textContent = count;
      tab.setAttribute('aria-pressed', String(tab.value === outcome));
    });
    visible = matches.filter(b => !outcome || b.dataset.result === outcome);
    buttons.forEach(button => { button.hidden = !visible.includes(button); });
    show(Math.max(0, visible.findIndex(b => b.dataset.id === question)), false, save);
  }
  function restore() {
    const params = new URLSearchParams(location.search);
    if (topic) topic.value = [...topic.options].find(o => o.value === params.get('topic'))?.value || '';
    outcome = tabs.find(tab => tab.value === params.get('result'))?.value || '';
    filter(params.get('question'), false);
  }
  window.addEventListener('popstate', restore);
  topic?.addEventListener('change', () => filter());
  tabs.forEach(tab => tab.addEventListener('click', () => {
    outcome = tab.value;
    filter();
  }));
  buttons.forEach(button => button.addEventListener('click', () => show(visible.indexOf(button))));
  previous.onclick = () => show(current - 1);
  next.onclick = () => show(current + 1);
  restore();
})();
