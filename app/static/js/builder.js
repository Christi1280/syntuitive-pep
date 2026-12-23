(() => {
  const form = document.querySelector('#builder');
  const list = document.querySelector('#questions');
  const {cards, draft, subjects, topics} = JSON.parse(document.querySelector('#config').textContent);
  const grade = form.elements.grade;
  form.elements.title.maxLength = 100;
  if (cards) form.elements.theme.maxLength = 100;
  const subject = form.elements.subject;
  function setSubjects() {
    subject.replaceChildren(...subjects[grade.value].map(key => new Option(key.replace('-', ' ').replace(/\b[a-z]/g, c => c.toUpperCase()), key)));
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
    button.textContent = (i+1)+'. '+(prompt.slice(0,42) || 'Missing prompt')+
      (cards ? '' : ' · '+points+(points==='1'?' mark':' marks'));
    if (node.querySelector(':invalid') || !node.querySelector('[name=answer]').value.trim())
      button.textContent += ' · Incomplete';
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
      document.getElementById('item-count').textContent += ' · '+marks+(marks===1?' mark':' marks');
    }
    [...list.children].forEach((node,i) => {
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
    document.getElementById('jump').selectedIndex = [...list.children].indexOf(event.target.closest('section'));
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
        for (const row of options) row.lastChild.disabled = options.length <= 2;
      }
      function option(text='',correct=false) {
        const row = document.createElement('div');
        const check = document.createElement('input');
        check.type = input('kind').value === 'multiple' ? 'checkbox' : 'radio';
        check.name = radio;
        check.checked = correct;
        check.setAttribute('aria-label','Correct answer');
        const label = document.createElement('input');
        label.placeholder = 'Answer option';
        label.maxLength = 180;
        label.value = text;
        const remove = document.createElement('button');
        remove.type = 'button';
        remove.className = 'button secondary';
        remove.textContent = 'Remove';
        remove.onclick = () => { row.remove(); sync(); rows.dispatchEvent(new Event('input',{bubbles:true})); };
        row.append(check,label,remove);
        rows.append(row);
      }
      rows.oninput = sync;
      group.querySelector('[data-op=option]').onclick = () => {
        option(); sync(); rows.dispatchEvent(new Event('input',{bubbles:true}));
      };
      const keys = input('answer').value.split(',').map(Number);
      const initial = input('choices').value.split(/\r?\n/);
      while (initial.length < 2) initial.push('');
      initial.forEach((text,i) => option(text,keys.includes(i+1)));
      input('kind').onchange = () => {
        const kind = input('kind').value;
        const picking = ['multiple','choice'].includes(kind);
        group.hidden = !picking;
        input('answer').parentElement.hidden = picking;
        input('answer').required = !picking;
        if (picking) {
          for (const row of rows.children) row.firstChild.type = kind==='multiple' ? 'checkbox' : 'radio';
          sync();
        } else if (input('kind').dataset.picking === 'yes') {
          input('answer').value = '';
        }
        input('kind').dataset.picking = picking ? 'yes' : 'no';
        node.querySelector('.grading').textContent = kind==='written' ? 'Teacher marking required · one criterion per mark' :
          kind==='multiple' ? 'Automatic · partial credit for multi-mark items deducts incorrect selections' : 'Automatically graded';
        input('rubric').parentElement.hidden = kind !== 'written';
        node.querySelector('.hint').textContent = ({
          written:'Example response / marking instructions',boolean:'Answer · true or false'
        })[kind] || 'Accepted answers separated by |';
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
  form.addEventListener('input',e=>{ if (e.target.name!=='room') changed=true; });
  dialog.addEventListener('beforetoggle',()=>suggest());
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
    for (const room of form.querySelectorAll('[data-grade]')) {
      room.disabled = room.dataset.grade !== grade.value;
      room.parentElement.hidden = room.disabled;
      if (!room.disabled) { eligible++; if (room.checked) selected++; }
    }
    document.getElementById('selection').textContent = eligible ? selected+' of '+eligible+' selected' :
      'Create a Grade '+grade.value+' classroom, then save and reopen this draft to share it.';
    document.getElementById('create-room').hidden=!!eligible;
    const previous = [...form.querySelectorAll('[name=room][checked]')];
    const removed = previous.filter(box=>box.disabled || !box.checked);
    const warning = document.getElementById('share-warning');
    const updates = previous.some(box=>!box.disabled && box.checked && (changed || box.hasAttribute('data-older')));
    warning.textContent = (removed.length ? 'Removing access for '+removed.map(box=>box.nextElementSibling.firstChild.textContent).join(', ')+'. ' : '')+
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
  form.addEventListener('invalid',event => {
    if (dialog.open) dialog.close();
    const node = event.target.closest('#questions section');
    if (node) {
      if (!list.querySelector('section:not([hidden]) :invalid')) choose(node);
      describe(node,[...list.children].indexOf(node));
    } else document.querySelector('#general').open = true;
  },true);
  suggest();
  document.querySelector('#add').onclick = () => { add(); active=list.lastElementChild; label(); form.dispatchEvent(new Event("input")); list.lastChild.querySelector('input,textarea').focus(); };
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
    event.target.setCustomValidity?.('');
    if (event.target.closest?.('#questions')) event.target.closest('section').querySelectorAll('[name]').forEach(c => c.setCustomValidity(''));
  };
  form.onsubmit = event => {
    if (event.submitter?.value === 'archive') return;
    if (!event.submitter) { event.preventDefault(); return; }
    const seen = new Set();
    if (!cards && list.children.length > 60) {
      event.preventDefault();
      document.getElementById('save-status').textContent = 'A test can have up to 60 questions.';
      return;
    }
    for (const [index,node] of [...list.children].entries()) {
      const field = key => node.querySelector('[name='+key+']');
      const lines = key => field(key).value.trim().split(/\r?\n/).map(s => s.trim());
      const fail = (key,message) => {
        event.preventDefault();
        if (dialog.open) dialog.close();
        choose(node);
        field(key).setCustomValidity((cards ? 'Card ' : 'Question ') + (index+1) + ': ' + message);
        field(key).reportValidity();
      };
      for (const input of node.querySelectorAll('[required]'))
        if (!input.value.trim()) return fail(input.name,'Enter a value.');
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
      if (kind === 'number' && answer.split('|').some(v=>!v.trim() || !Number.isFinite(Number(v))))
        return fail('answer','Enter a number for each accepted answer.');
      if (['short','blank','number'].includes(kind) && answer.split('|').some(v=>!v.trim() || v.trim().length>200))
        return fail('answer','Enter up to 200 characters per accepted answer.');
      if (kind === 'boolean' && !/^(true|false)$/i.test(answer)) return fail('answer','Enter true or false.');
      if (['choice','multiple'].includes(kind)) {
        const rows = node.querySelector('.options div');
        const choices = [...rows.children].map(row => row.children[1].value.trim());
        if (choices.length < 2 || choices.length > 8 || choices.includes('') || new Set(choices).size !== choices.length)
          return fail(rows.firstChild.firstChild.name,'Enter 2 to 8 distinct, nonempty options.');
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
    if (event.submitter.value==='publish') {
      const warning = document.getElementById('share-warning').textContent;
      if (warning && !confirm(warning+' Continue?')) { event.preventDefault(); return; }
      dialog.close();
    }
  };
})();
