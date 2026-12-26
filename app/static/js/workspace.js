(() => {
  const drawer = document.getElementById('drawer');
  const menu = document.getElementById('account');
  const trigger = menu.querySelector('summary');
  const links = [...menu.querySelectorAll('a,button')];
  const expanded = () => drawer.getAttribute('aria-expanded') === 'true';
  drawer.onclick = () => {
    menu.open = false;
    drawer.setAttribute('aria-expanded', !expanded());
    if (expanded()) document.querySelector('#rail a:not(:first-child)')?.focus();
  };
  function closeOutside(event) {
    if (!menu.contains(event.target)) menu.open = false;
    if (!event.target.closest('#drawer,#rail')) drawer.setAttribute('aria-expanded', 'false');
    for (const node of document.querySelectorAll('.tip[open],.more[open]'))
      if (!node.contains(event.target)) node.open = false;
  }
  document.addEventListener('click', closeOutside);
  document.addEventListener('focusin', closeOutside);
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape') {
      if (menu.open) { menu.open = false; trigger.focus(); }
      if (expanded()) { drawer.click(); drawer.focus(); }
      for (const node of document.querySelectorAll('.tip[open],.more[open]')) {
        node.open = false;
        node.querySelector('summary').focus();
      }
    }
    if (menu.contains(event.target) && ['ArrowDown','ArrowUp','End','Home'].includes(event.key)) {
      event.preventDefault();
      menu.open = true;
      const i = links.indexOf(event.target);
      const prev = event.key === 'ArrowUp';
      links[event.key === 'Home' ? 0 : event.key === 'End' || (prev && i < 0) ? links.length-1 :
        (i + links.length + (prev ? -1 : 1)) % links.length].focus();
    }
  });

  const form = document.getElementById('library');
  if (form) {
    const list = document.getElementById('collection');
    const cards = [...list.querySelectorAll('.resource')];
    const groups = [...list.querySelectorAll('[data-group]')];
    const weak = document.getElementById('weak-note');
    const more = document.getElementById('more-results');
    const fields = form.elements;
    const subjects = [...fields.subject.options];
    const topics = fields.topic && [...fields.topic.options];
    const key = 'academy.library.' + form.dataset.user + '.' + form.dataset.kind;
    const batch = groups.length ? 24 * groups.length : 24;
    let limit = batch;
    function options(select, all, allowed) {
      const value = select.value;
      select.replaceChildren(...all.filter(o => !o.value || allowed.has(o.value)));
      select.value = allowed.has(value) ? value : '';
    }
    function update(resetLimit=true) {
      if (resetLimit) limit = batch;
      const grade = fields.grade.value;
      options(fields.subject, subjects, new Set(!grade ? subjects.map(o => o.value) :
        grade === '4' ? ['literacy','numeracy'] : ['mathematics','language-arts']));
      const match = (card, props) => props.every(k => !fields[k]?.value || card.dataset[k] === fields[k].value);
      if (topics) options(fields.topic, topics, new Set(cards.filter(c => match(c,['grade','subject','source'])).map(c => c.dataset.topic)));
      if (fields.sort) {
        cards.sort((a,b) => fields.sort.value === 'title' ? a.dataset.title.localeCompare(b.dataset.title) :
          Number(b.dataset.updated)-Number(a.dataset.updated));
        list.append(...cards);
      }
      let n = 0;
      const counts = new Map();
      const q = fields.q.value.trim().toLowerCase();
      for (const card of cards) {
        const show = match(card,['grade','subject','source','topic','status']) && card.dataset.title.toLowerCase().includes(q);
        const visible = show && (!weak || weak.hidden || Number(card.dataset.difficult)>0);
        card.hidden = !visible || ++n > limit;
        if (visible) counts.set(card.dataset.subject,(counts.get(card.dataset.subject)||0)+1);
      }
      for (const header of groups) {
        const count = counts.get(header.dataset.group) || 0;
        header.hidden = counts.size < 2 || !count || !cards.some(c => !c.hidden && c.dataset.subject === header.dataset.group);
        header.querySelector('small').textContent = count + (count === 1 ? ' set' : ' sets');
      }
      const label = form.dataset.kind === 'cards' ? 'set' : 'test';
      document.getElementById('matches').textContent = n + ' ' + label + (n===1 ? '' : 's');
      document.getElementById('empty').hidden = n > 0;
      more.hidden = n <= limit;
      try { sessionStorage.setItem(key, JSON.stringify(Object.fromEntries(new FormData(form)))); } catch {}
    }
    try {
      const previous = JSON.parse(sessionStorage.getItem(key) || '{}');
      for (const field of form.querySelectorAll('[name]'))
        if (Object.hasOwn(previous,field.name)) field.value = previous[field.name];
    } catch {}
    const params = new URLSearchParams(location.search);
    if (weak || params.has('grade')) {
      for (const field of form.querySelectorAll('[name]')) field.value = params.get(field.name) || '';
    }
    form.oninput = () => update();
    form.onsubmit = e => e.preventDefault();
    form.onreset = e => {
      e.preventDefault();
      for (const control of form.querySelectorAll('[name]')) control.value = '';
      fields.grade.value = form.dataset.default;
      if (weak) weak.hidden = true;
      history.replaceState(null,'','?view='+form.dataset.kind);
      if (fields.sort) fields.sort.value = 'recent';
      update();
    };
    more.onclick = () => { limit += batch; update(false); };
    update();
  }

  function localDates() {
    // Day first, to match the dates the server writes.
    const format = new Intl.DateTimeFormat('en-US',{month:'short',day:'numeric',year:'numeric',hour:'numeric',minute:'2-digit',hour12:true});
    for (const el of document.querySelectorAll('time[data-local]')) {
      const date = new Date(Number(el.dataset.local)*1000);
      el.dateTime = date.toISOString();
      const part = Object.fromEntries(format.formatToParts(date).map(p => [p.type,p.value]));
      el.textContent = `${part.day} ${part.month} ${part.year}, ${part.hour}:${part.minute} ${part.dayPeriod}`;
    }
  }
  localDates();
  // On phones a long row of filters would push the records off the screen, so it folds behind one button.
  for (const filters of document.querySelectorAll('.filters')) {
    const choices = [...filters.querySelectorAll('label:not(.search) select')];
    if (choices.length < 3) continue;
    const fold = document.createElement('button');
    fold.type = 'button';
    fold.className = 'button secondary fold';
    const count = () => {
      const used = choices.filter(field => field.name !== 'sort' && field.value && field.value !== 'all' &&
        !(field.name === 'grade' && field.value === filters.dataset.default)).length;
      fold.textContent = used ? `Filters (${used} on)` : 'Filters';
    };
    fold.setAttribute('aria-expanded','false');
    fold.onclick = () => fold.setAttribute('aria-expanded',fold.getAttribute('aria-expanded') === 'false');
    filters.addEventListener('input',count);
    filters.addEventListener('reset',() => setTimeout(count));
    const search = filters.querySelector('.search');
    if (search) search.after(fold);
    else filters.prepend(fold);
    count();
  }
  for (const filters of document.querySelectorAll('form.auto')) {
    const records = document.getElementById('records');
    if (!records) {
      filters.onchange = () => filters.requestSubmit();
      continue;
    }
    let timer, controller;
    async function refresh() {
      const url = location.pathname + '?' + new URLSearchParams(new FormData(filters));
      controller = new AbortController();
      const {signal} = controller;
      records.setAttribute('aria-busy','true');
      try {
        const response = await fetch(url,{signal});
        const result = new DOMParser().parseFromString(await response.text(),'text/html').getElementById('records');
        if (!response.ok || !result) throw new Error();
        if (!signal.aborted) {
          records.replaceChildren(...result.childNodes);
          localDates();
          history.replaceState(null,'',url);
        }
      } catch {
        if (!signal.aborted) location.assign(url);
      } finally {
        if (!signal.aborted) records.removeAttribute('aria-busy');
      }
    }
    filters.oninput = event => {
      controller?.abort();
      clearTimeout(timer);
      timer = setTimeout(refresh,event.target.type === 'search' ? 250 : 0);
    };
  }
  const modal = document.getElementById('join-room');
  if (modal) {
    const join = modal.querySelector('form');
    const submit = join.querySelector('[name=action]');
    const feedback = modal.querySelector('#join-feedback');
    const params = new URLSearchParams(location.search);
    document.getElementById('open-join').onclick = () => modal.showModal();
    document.getElementById('cancel-join').onclick = () => modal.close();
    if (params.has('join')) {
      if (params.get('join') === 'error') {
        const message = document.querySelector('.account-alert');
        feedback.textContent = message?.textContent || 'Check your code and try again.';
        message?.remove();
      }
      modal.showModal();
      history.replaceState(null,'','?view=rooms');
    }
    join.onsubmit = () => {
      if (!join.elements.code.value.trim()) {
        feedback.textContent = 'Enter the class code from your teacher.';
        return false;
      }
      submit.disabled = true;
      submit.textContent = 'Requesting access…';
    };
    window.addEventListener('pageshow', () => {
      submit.disabled = false;
      submit.textContent = 'Request Access';
    });
  }
  const profile = document.querySelector('.preferences');
  if (profile) {
    const name = profile.querySelector('[name=name]');
    const save = name.form.querySelector('[value=profile]');
    const grade = name.form.elements.grade;
    const initial = grade?.querySelector('[selected]')?.value;
    function checkProfile() {
      save.disabled = !name.value.trim() || (name.value.trim() === name.defaultValue && grade?.value === initial);
    }
    name.form.addEventListener('input',checkProfile);
    window.addEventListener('pageshow',checkProfile);
    checkProfile();
    name.maxLength = 60;
    name.required = true;
    name.oninput = () => name.setCustomValidity(name.value.trim() ? '' : 'Enter your display name.');
    for (const field of profile.querySelectorAll('input[type=password]')) {
      const toggle = document.createElement('button');
      toggle.type = 'button';
      toggle.textContent = 'Show';
      const label = field.parentNode.textContent.trim();
      toggle.setAttribute('aria-label','Show ' + label);
      field.parentNode.classList.add('password');
      field.after(toggle);
      toggle.onclick = () => {
        field.type = field.type === 'password' ? 'text' : 'password';
        toggle.textContent = field.type === 'password' ? 'Show' : 'Hide';
        toggle.setAttribute('aria-label',toggle.textContent+' '+label);
      };
    }
    const confirm = profile.querySelector('[name=confirm]');
    confirm.form.oninput = () => {
      const password = confirm.form.elements.password.value;
      const matched = password && confirm.value === password;
      confirm.setCustomValidity(matched ? '' : 'Passwords must match.');
      const length = document.getElementById('length-check');
      const match = document.getElementById('match-check');
      length.textContent = password.length >= 12 && password.length <= 128 ? 'Password length OK' : 'Use 12–128 characters';
      match.textContent = matched ? 'Passwords match' : confirm.value ? 'Passwords do not match' : 'Confirm your password';
      length.classList.toggle('valid',password.length >= 12 && password.length <= 128);
      match.classList.toggle('valid',!!matched);
    };
  }
  const copy = document.getElementById('copy');
  if (copy) copy.onclick = async () => {
    try {
      await navigator.clipboard.writeText(document.getElementById('code').textContent);
      copy.textContent = 'Copied';
    } catch { copy.textContent = 'Select and copy the code above'; }
  };
  for (const opener of document.querySelectorAll('[data-open]')) {
    const modal = document.getElementById(opener.dataset.open);
    const open = () => {
      if (!modal.open) modal.showModal();
    };
    opener.onclick=open;
    for (const button of modal.querySelectorAll('[data-close]')) button.onclick=()=>modal.close();
    if (location.hash==='#'+modal.id) window.addEventListener('load',open,{once:true});
    modal.onclose=()=>{
      if (location.hash==='#'+modal.id) history.replaceState(null,'',location.pathname+location.search);
    };
  }
  const editor = document.querySelector('#marks,#builder');
  if (editor) {
    let dirty = false;
    editor.addEventListener('input', event => {
      if (editor.id === 'builder' && (event.target.id === 'jump' || event.target.name === 'room')) return;
      dirty = true;
      const note = document.getElementById('save-status');
      if (note) note.textContent = 'Unsaved changes';
    });
    window.addEventListener('submit', async e => {
      if (e.target !== editor || e.defaultPrevented) return;
      const note = document.getElementById('save-status');
      e.preventDefault();
      if (editor.inert) return;
      const data = new FormData(editor,e.submitter);
      if (editor.id==='builder') {
        for (const key of [...data.keys()])
          if (!['action','csrf_token','room','data','draft_key','confirmed'].includes(key)) data.delete(key);
      }
      editor.inert = true;
      note.textContent = 'Saving…';
      try {
        const send = () => fetch(editor.getAttribute('action') || location.href,{method:'POST',body:data,headers:{'X-Editor':'save'}});
        let response = await send();
        while (response.status === 409) {
          const question = (await response.clone().json().catch(() => ({}))).confirm;
          if (!question) break;
          if (!await agree(question)) {
            editor.inert = false;
            note.textContent = dirty ? 'Unsaved changes' : 'Nothing was changed';
            return;
          }
          data.set('confirmed',question.confirmed);
          response = await send();
        }
        if (response.status === 400 && /CSRF/.test(await response.clone().text())) throw Error('ended');
        if (!response.ok) throw Error();
        const result = await response.json();
        if (!result.next) throw Error();
        const next = new URL(result.next, location.href);
        if (editor.id === 'builder' && e.submitter?.value === 'save') {
          // A fragment-only navigation leaves the old editor inert after saving.
          const item = document.getElementById('jump')?.selectedIndex;
          if (item > 0) next.searchParams.set('item', item + 1);
        }
        dirty = false;
        location.replace(next);
      } catch (error) {
        editor.inert = false;
        note.textContent = error.message === 'ended'
          ? 'Not saved. You have been logged out. Copy your new text, log in, then open this page again.'
          : editor.id === 'builder' ? 'Not confirmed. Your work is still on this page. Check your connection and try again. It will not make a second copy.'
          : 'Not saved. Check your entries and connection, then try again.';
        note.scrollIntoView({block:'center'});
      }
    });
    // The server says when students have started. Nothing changes until the teacher answers.
    function agree(question) {
      const modal = document.getElementById('closing');
      const count = (n,noun) => n + ' ' + noun + (n === 1 ? '' : 's');
      const work = [question.tests && count(question.tests,'test'), question.rounds && count(question.rounds,'flashcard round')];
      modal.querySelector('#closing-changed').hidden = !question.changed;
      modal.querySelector('#closing-count').textContent = count(question.students,'student') +
        (question.students === 1 ? ' has' : ' have') + ' unfinished work: ' + work.filter(Boolean).join(' and ') + '.';
      modal.querySelector('#closing-effect').textContent = question.consequence + ' Completed work, marks and feedback stay in history.';
      modal.querySelector('[value=go]').textContent = question.label;
      return new Promise(resolve => {
        modal.returnValue = '';
        for (const button of modal.querySelectorAll('button')) button.onclick = () => modal.close(button.value);
        modal.onclose = () => resolve(modal.returnValue === 'go');
        modal.showModal();
      });
    }
    document.addEventListener('session:ended', event => { if (dirty) event.preventDefault(); });
    window.addEventListener('pageshow', () => { editor.inert=false; });
    window.addEventListener('beforeunload', e => {
      if (dirty) { e.preventDefault(); e.returnValue = true; }
    });
  }
})();

// A second click while a form is on its way would repeat the action or show an error for work that succeeded.
(() => {
  const sent = new Set();
  window.addEventListener('submit', event => {
    const form = event.target;
    if (event.defaultPrevented || form.method !== 'post') return;
    if (sent.has(form)) return event.preventDefault();
    sent.add(form);
    setTimeout(() => sent.delete(form), 10000);
  });
  window.addEventListener('pageshow', () => sent.clear());
})();
