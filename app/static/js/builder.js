(() => {
  const form = document.querySelector('#builder');
  const list = document.querySelector('#questions');
  const {cards, draft, subjects, topics} = JSON.parse(document.querySelector('#config').textContent);
  // On a phone, reopening a draft should put its content within reach.
  if (draft && matchMedia('(max-width: 690px)').matches) {
    form.querySelector('.editor-settings').open = false;
  }
  const grade = form.elements.grade;
  form.elements.title.maxLength = 100;
  if (cards) form.elements.theme.maxLength = 100;
  const subject = form.elements.subject;
  function setSubjects() {
    const previous = subject.value;
    subject.replaceChildren(...subjects[grade.value].map(key => new Option(key.replace('-', ' ').replace(/\b[a-z]/g, c => c.toUpperCase()), key)));
    if (subjects[grade.value].includes(previous)) subject.value = previous;
  }
  function updateTopics(select) {
    const old = select.value;
    const target = ({literacy:'language-arts', numeracy:'mathematics'})[subject.value] || subject.value;
    select.replaceChildren(new Option('Unclassified',''));
    for (const topic of Object.values(topics)) {
      if (topic.verified && topic.grade === Number(grade.value) && topic.subject === target)
        select.add(new Option(topic.name, topic.id, false, old === topic.id));
    }
  }
  subject.onchange = () => list.querySelectorAll('[name=topic]').forEach(updateTopics);
  grade.onchange = () => { setSubjects(); subject.onchange(); };
  const outline = document.getElementById('outline');
  let active;
  function describe(node,i) {
    if (cards) return;
    const prompt = node.querySelector('[name=prompt]').value.trim();
    const points = node.querySelector('[name=marks]')?.value;
    const button = outline.children[i];
    const note = document.createElement('small');
    note.textContent = points+(points==='1'?' mark':' marks');
    const incomplete = node.querySelector(':invalid') || !node.querySelector('[name=answer]').value.trim();
    if (incomplete) note.textContent += ', incomplete';
    button.classList.toggle('incomplete',Boolean(incomplete));
    const title = document.createElement('span');
    title.textContent = (i+1)+'. '+(prompt || 'Missing prompt');
    button.replaceChildren(title,note);
    document.getElementById('jump').options[i].text = (i+1)+'. '+(prompt.slice(0,60) || 'Missing prompt')+(incomplete ? ' (incomplete)' : '');
  }
  function choose(node,focus=false) {
    active = node;
    [...list.children].forEach((item,i) => {
      if (cards) { if (item===active) document.getElementById("jump").selectedIndex=i; return; }
      item.hidden = item !== active;
      outline.children[i].setAttribute('aria-current',String(item===active));
      if (item===active) document.getElementById('jump').selectedIndex=i;
    });
    if (focus) active.querySelector('[name=prompt]').focus();
  }
  function label() {
    outline?.replaceChildren();
    const jump = document.getElementById('jump');
    const selected = jump.selectedIndex;
    jump.replaceChildren();
    const noun = cards ? 'Card' : 'Question';
    document.getElementById('item-count').textContent = list.children.length + ' ' + noun.toLowerCase() + (list.children.length === 1 ? '' : 's');
    if (!cards) {
      const marks = [...list.querySelectorAll('[name=marks]')].reduce((n,f)=>n+Number(f.value),0);
      document.getElementById('item-count').textContent += ', '+marks+(marks===1?' mark':' marks');
    }
    const atLimit = !cards && list.children.length >= 60;
    document.getElementById('add').disabled = atLimit;
    if (atLimit) document.getElementById('item-count').textContent += '. Limit reached';
    [...list.children].forEach((node,i) => {
      node.querySelector('[data-op=duplicate]').disabled = atLimit;
      const name = noun + ' ' + (i+1);
      node.querySelector('h2').textContent = name;
      jump.add(new Option(name, i));
      if (!cards) {
        const button = document.createElement('button');
        button.type = 'button';
        button.onclick = () => choose(node,true);
        outline.append(button);
        describe(node,i);
      }
      node.querySelector('[data-op=up]').disabled = !i;
      node.querySelector('[data-op=down]').disabled = !node.nextElementSibling;
      node.querySelector('[data-op=remove]').disabled = list.children.length === 1;
    });
    choose(active?.isConnected ? active : list.children[Math.max(0,Math.min(selected,list.children.length-1))]);
  }
  list.addEventListener('focusin', event => {
    active = event.target.closest('section');
    document.getElementById('jump').selectedIndex = [...list.children].indexOf(active);
  });
  document.getElementById('jump').onchange = event => {
    const node = list.children[event.target.value];
    choose(node);
    node.scrollIntoView({block:'center'});
    node.querySelector('[name=prompt]').focus({preventScroll:true});
  };
  let sequence = 0;
  function serialize(node) {
    return Object.fromEntries([...node.querySelectorAll('[name]:not([name^="correct-"])')].map(
      c => [c.name,c.name === 'marks' ? Number(c.value) : c.value]));
  }
  function add(item={}) {
    const node = document.querySelector('#question').content.firstElementChild.cloneNode(true);
    const input = key => node.querySelector('[name='+key+']');
    if (!cards) {
      input('section').maxLength = 80;
      updateTopics(input('topic'));
    }
    for (const control of node.querySelectorAll('[name]'))
      if (Object.hasOwn(item, control.name)) control.value = item[control.name];
    if (!cards) {
      const group = node.querySelector('.options');
      const rows = group.querySelector('div');
      const radio = 'correct-' + (++sequence);
      function sync() {
        const options = [...rows.children];
        input('choices').value = options.map(row => row.children[1].value).join('\n');
        input('answer').value = options.flatMap((row,i) => row.firstChild.checked ? [i+1] : []).join(',');
        group.querySelector('[data-op=option]').disabled = options.length >= 8;
        options.forEach((row,i) => {
          row.firstChild.setAttribute('aria-label','Option '+(i+1)+' is correct');
          row.children[1].setAttribute('aria-label','Option '+(i+1));
          row.lastChild.setAttribute('aria-label','Remove option '+(i+1));
          row.lastChild.disabled = options.length <= 2;
        });
      }
      function option(text='',correct=false) {
        const row = document.createElement('div');
        const check = document.createElement('input');
        check.type = input('kind').value === 'multiple' ? 'checkbox' : 'radio';
        check.name = radio;
        check.checked = correct;
        const label = document.createElement('input');
        label.placeholder = 'Answer option';
        label.maxLength = 180;
        label.value = text;
        const remove = document.createElement('button');
        remove.type = 'button';
        remove.className = 'button secondary';
        remove.textContent = '×';
        remove.title = 'Remove option';
        remove.onclick = () => { row.remove(); sync(); rows.dispatchEvent(new Event('input',{bubbles:true})); };
        row.append(check,label,remove);
        rows.append(row);
      }
      rows.oninput = sync;
      group.querySelector('[data-op=option]').onclick = () => {
        option(); sync(); rows.lastChild.children[1].focus(); rows.dispatchEvent(new Event('input',{bubbles:true}));
      };
      const pickingInitially = ['choice','multiple'].includes(input('kind').value);
      const keys = pickingInitially ? input('answer').value.split(',').map(Number) : [];
      let textAnswer = pickingInitially ? '' : input('answer').value;
      const initial = input('choices').value.split(/\r?\n/);
      while (initial.length < 2) initial.push('');
      initial.forEach((text,i) => option(text,keys.includes(i+1)));
      sync();
      if (!pickingInitially) input('answer').value = textAnswer;
      input('kind').onchange = () => {
        const kind = input('kind').value;
        const picking = ['multiple','choice'].includes(kind);
        group.hidden = !picking;
        input('answer').parentElement.hidden = picking;
        input('answer').required = !picking;
        if (picking) {
          if (input('kind').dataset.picking === 'no') textAnswer=input('answer').value;
          group.querySelector('legend').textContent = kind==='multiple'
            ? 'Select every correct answer' : 'Select the correct answer';
          for (const row of rows.children) row.firstChild.type = kind==='multiple' ? 'checkbox' : 'radio';
          sync();
        } else if (input('kind').dataset.picking === 'yes') {
          input('answer').value = textAnswer;
        }
        input('kind').dataset.picking = picking ? 'yes' : 'no';
        node.querySelector('.grading').textContent = kind==='written' ? 'You mark this one. Write one criterion for each mark.' :
          kind==='multiple' ? 'Marked automatically. Wrong selections reduce partial credit.' : 'Marked automatically.';
        input('rubric').parentElement.hidden = kind !== 'written';
        node.querySelector('.hint').textContent = ({
          written:'Example response / marking instructions',boolean:'Answer, true or false'
        })[kind] || 'Accepted answers. Separate alternatives with |';
      };
      input('kind').onchange();
    }
    node.onclick = event => {
      const action = event.target.dataset.op;
      if (!action || action==='option') return;
      if (action==='duplicate') {
        add(serialize(node));
        node.after(list.lastElementChild);
        active = node.nextElementSibling;
      }
      if (action === 'remove' && !confirm('Remove this item from your draft?')) return;
      form.dispatchEvent(new Event('input'));
      if (action === 'remove' && list.children.length > 1) node.remove();
      if (action === 'up' && node.previousElementSibling) node.previousElementSibling.before(node);
      if (action === 'down' && node.nextElementSibling) node.nextElementSibling.after(node);
      label();
      if (cards || action==='duplicate' || action==='remove') active.querySelector('[name=prompt]').focus();
    };
    list.append(node);
    if (cards) requestAnimationFrame(()=>node.querySelectorAll('textarea').forEach(resizeCard));
  }
  function resizeCard(field) {
    field.style.height='auto';
    field.style.height=(field.scrollHeight+3)+'px';
  }
  const fields = cards ? ['subject','title','theme','description'] : ['subject','timing','minutes','title','description','instructions'];
  let changed=false;
  const dialog = document.getElementById('publish');
  form.addEventListener('input',e=>{
    if (e.target.name!=='room' && e.target.id!=='jump') changed=true;
  });
  const destinations = [...dialog.querySelectorAll('[name=room]')];
  const previous = destinations.filter(room => room.defaultChecked);
  const roomSearch = document.getElementById('room-search');
  const roomName = room => room.nextElementSibling.firstChild.textContent;
  function filterRooms() {
    const term = roomSearch.value.trim().toLowerCase();
    for (const room of destinations) {
      // Filtering hides a destination without changing its publication rights.
      room.parentElement.hidden = room.disabled || (term && !roomName(room).toLowerCase().includes(term));
    }
    document.getElementById('room-no-match').hidden = !term || destinations.some(room => !room.parentElement.hidden);
  }
  roomSearch.oninput = event => {
    event.stopPropagation();
    filterRooms();
  };
  roomSearch.onkeydown = event => {
    if (event.key === 'Enter') event.preventDefault();
  };
  function resetSelection() {
    roomSearch.value = '';
    for (const room of destinations) room.checked = room.defaultChecked;
    suggest();
  }
  dialog.addEventListener('cancel', resetSelection);
  for (const close of dialog.querySelectorAll('[data-close]')) close.addEventListener('click', resetSelection);
  function suggest() {
    const prefix = 'Grade '+grade.value+' '+subject.selectedOptions[0].text;
    const title = form.elements.title.value.trim();
    const heading = title ? (title.startsWith(prefix+' — ') ? title : prefix+' — '+title)
      : prefix + (cards ? ' Flashcard Set' : ' Practice Test');
    for (const id of ['suggestion','publication-title']) document.getElementById(id).textContent=heading;
    if (!cards) {
      const untimed = form.elements.timing.value==='untimed';
      form.elements.minutes.parentElement.hidden=untimed;
      if (untimed && !form.elements.minutes.validity.valid) form.elements.minutes.value=30;
    }
    let eligible = 0, selected = 0;
    for (const room of destinations) {
      room.disabled = room.dataset.grade !== grade.value;
      if (!room.disabled) { eligible++; if (room.checked) selected++; }
    }
    roomSearch.hidden = eligible <= 8;
    if (roomSearch.hidden) roomSearch.value = '';
    filterRooms();
    document.getElementById('selection').textContent = eligible ? 'Grade '+grade.value+' classrooms, '+selected+' of '+eligible+' selected' :
      'Save your draft, create a Grade '+grade.value+' classroom, then reopen the draft to share it.';
    document.getElementById('create-room').hidden=!!eligible;
    const removed = previous.filter(box=>box.disabled || !box.checked);
    const warning = document.getElementById('share-warning');
    const updates = previous.some(box=>!box.disabled && box.checked && (changed || box.hasAttribute('data-older')));
    warning.textContent = (removed.length ? 'Removing access for '+removed.map(roomName).join(', ')+'. ' : '')+
      (updates ? 'Selected classrooms will receive the latest draft. ' : '')+
      (updates || removed.length ? 'Replacing or removing a version closes unfinished work. Completed work stays in history.' : '');
    form.querySelector('[value=publish]').disabled = !selected;
  }
  form.addEventListener('input', suggest);
  grade.addEventListener('change', () => queueMicrotask(suggest));
  if (draft) grade.value = draft.grade;
  setSubjects();
  if (draft) {
    for (const field of fields)
      if (draft[field] != null) form.elements[field].value = draft[field];
    draft.questions.forEach(add);
  } else add();
  label();
  const url = new URL(location.href);
  if (url.searchParams.has('item')) {
    const node = list.children[Number(url.searchParams.get('item')) - 1];
    url.searchParams.delete('item');
    history.replaceState(null, '', url);
    if (node) {
      choose(node);
      requestAnimationFrame(() => {
        node.querySelector('[name=prompt]').focus({preventScroll:true});
        node.scrollIntoView({block:'start'});
        if (!cards) outline.querySelector('[aria-current=true]').scrollIntoView({block:'nearest'});
      });
    }
  }
  suggest();
  // Enter in a one-line field would press Preview and leave the editor.
  form.addEventListener('keydown', event => {
    if (event.key === 'Enter' && event.target.matches('input:not([type=checkbox],[type=radio])')) event.preventDefault();
  });
  document.querySelector('#add').onclick = () => { add(); active=list.lastElementChild; label(); form.dispatchEvent(new Event("input")); active.querySelector('[name=prompt]').focus(); };
  if (cards) {
    const append = () => document.getElementById('add').click();
    document.getElementById('append-card').onclick=append;

    list.oninput=e=>{ if (e.target.matches('textarea')) resizeCard(e.target); };
    list.onkeydown=e=>{
      if (e.key==='Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); append(); }
    };
    let width=0;
    new ResizeObserver(([entry])=>{
      if (entry.contentRect.width!==width) {
        width=entry.contentRect.width;
        list.querySelectorAll('textarea').forEach(resizeCard);
      }
    }).observe(list);
  }
  form.oninput = event => {
    if (event.target.name === 'marks') label();
    const item = event.target.closest?.('#questions section');
    if (item) queueMicrotask(() => describe(item,[...list.children].indexOf(item)));
    if (lastError) {
      lastError.setCustomValidity('');
      lastError = null;
    }
  };
  // Reveal and focus one invalid field at a time, including offscreen questions.
  let lastError;
  function invalid(event, control, message) {
    event.preventDefault();
    if (dialog.open) dialog.close();
    const node = control.closest('#questions section');
    const details = control.closest('details');
    if (details) details.open = true;
    if (node) choose(node);
    if (message) {
      control.setCustomValidity(message);
      lastError = control;
    }
    if (node) describe(node,[...list.children].indexOf(node));
    control.scrollIntoView({block:'center'});
    control.reportValidity();
  }
  form.onsubmit = event => {
    if (!event.submitter) { event.preventDefault(); return; }
    // The shared submit handler confirms archiving without validating discarded edits.
    if (event.submitter.value==='archive') return;
    for (const field of form.querySelectorAll('.basics [name]')) {
      if (!field.validity.valid) return invalid(event,field);
      if (field.required && !field.value.trim()) return invalid(event,field,'Enter a value.');
    }
    const seen = new Set();
    for (const [index,node] of [...list.children].entries()) {
      const field = key => node.querySelector('[name='+key+']');
      const lines = key => field(key).value.trim().split(/\r?\n/).map(s => s.trim());
      const fail = (key,message) => invalid(event,typeof key==='string' ? field(key) : key,
        (cards ? 'Card ' : 'Question ') + (index+1) + ': ' + message);
      for (const input of node.querySelectorAll('[required]')) {
        if (!input.validity.valid) return invalid(event,input);
        if (!input.value.trim()) return fail(input,'Enter a value.');
      }
      if (cards) {
        const key = JSON.stringify([field('prompt').value.trim(),field('answer').value.trim()]);
        if (seen.has(key)) return fail('prompt','This front and back already appear in the set.');
        seen.add(key);
        continue;
      }
      const kind = field('kind').value;
      const answer = field('answer').value.trim();
      if (kind === 'written' && (lines('rubric').length !== Number(field('marks').value) || lines('rubric').includes('')))
        return fail('rubric','Enter one rubric line for each mark.');
      if (kind === 'number' && answer.split('|').some(v=>!v.trim() || !Number.isFinite(Number(v)) || Math.abs(Number(v)) > 100000000))
        return fail('answer','Enter numbers between −100,000,000 and 100,000,000.');
      if (['short','blank','number'].includes(kind) && answer.split('|').some(v=>!v.trim() || v.trim().length>200))
        return fail('answer','Enter up to 200 characters per accepted answer.');
      if (kind === 'boolean' && !/^(true|false)$/i.test(answer)) return fail('answer','Enter true or false.');
      if (['choice','multiple'].includes(kind)) {
        const rows = node.querySelector('.options div');
        const choices = [...rows.children].map(row => row.children[1].value.trim());
        const bad = choices.findIndex((choice,i) => !choice || choices.indexOf(choice)!==i);
        if (bad!==-1) return fail(rows.children[bad].children[1],
          choices[bad] ? 'This option is already listed.' : 'Enter an answer option.');
        const keys = answer.split(',').map(s => s.trim());
        if (keys.some(k => !/^[1-8]$/.test(k) || Number(k)>choices.length) || new Set(keys).size !== keys.length || (kind==='choice' && keys.length!==1))
          return fail(rows.firstChild.firstChild.name,'Select the correct answer(s).');
      }
    }
    const data = {};
    for (const key of [...fields,'grade'])
      data[key] = form.elements[key].value;
    data.grade = Number(data.grade);
    if (!cards) data.minutes = Number(data.minutes);
    data.questions = [...list.children].map(serialize);
    form.elements.data.value = JSON.stringify(data);
    // The dialog has already said what changes. The server asks again if students are in the middle of something.
    if (event.submitter.value==='publish') dialog.close();
  };
})();
