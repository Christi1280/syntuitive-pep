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
  function label() {
    const jump = document.getElementById('jump');
    const selected = jump.selectedIndex;
    jump.replaceChildren();
    const noun = cards ? 'Card' : 'Question';
    document.getElementById('item-count').textContent = list.children.length + ' ' + noun.toLowerCase() + (list.children.length === 1 ? '' : 's');
    if (!cards) document.getElementById('item-count').textContent += ' · ' +
      [...list.querySelectorAll('[name=marks]')].reduce((n,f) => n+Number(f.value),0) + ' marks';
    [...list.children].forEach((node,i) => {
      const name = noun + ' ' + (i+1);
      node.querySelector('h2').textContent = name;
      jump.add(new Option(name, i));
      node.querySelector('[data-op=up]').disabled = !i;
      node.querySelector('[data-op=down]').disabled = !node.nextElementSibling;
      node.querySelector('[data-op=remove]').disabled = list.children.length === 1;
    });
    jump.selectedIndex = Math.max(0, Math.min(selected,list.children.length-1));
  }
  list.addEventListener('focusin', event => {
    document.getElementById('jump').selectedIndex = [...list.children].indexOf(event.target.closest('section'));
  });
  document.getElementById('jump').onchange = event => {
    const node = list.children[event.target.value];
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
        node.nextElementSibling.querySelector('[name=prompt]').focus();
      }
      if (action === 'remove' && !confirm('Remove this item from your draft?')) return;
      form.dispatchEvent(new Event('input'));
      if (action === 'remove' && list.children.length > 1) node.remove();
      if (action === 'up' && node.previousElementSibling) node.previousElementSibling.before(node);
      if (action === 'down' && node.nextElementSibling) node.nextElementSibling.after(node);
      label();
    };
    list.append(node);
    label();
  }
  const fields = cards ? ['subject','title','theme','description'] : ['subject','timing','minutes','title','description','instructions'];
  function suggest() {
    const label = subject.selectedOptions[0].text.replace(/\b[a-z]/g, c => c.toUpperCase());
    document.querySelector('#suggestion').textContent = 'Grade ' + grade.value + ' ' + label +
      (form.elements.title.value ? ' — ' + form.elements.title.value : ' Practice Test');
    document.getElementById('publication-title').textContent = document.getElementById('suggestion').textContent;
    let eligible = 0, selected = 0;
    for (const room of form.querySelectorAll('[data-grade]')) {
      room.disabled = room.dataset.grade !== grade.value;
      room.parentElement.hidden = room.disabled;
      if (!room.disabled) { eligible++; if (room.checked) selected++; }
    }
    document.getElementById('selection').textContent = eligible ? selected + ' of ' + eligible + ' eligible classrooms selected' : 'No classrooms for this grade yet.';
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
  suggest();
  document.querySelector('#add').onclick = () => { add(); form.dispatchEvent(new Event("input")); list.lastChild.querySelector('input,textarea').focus(); };
  form.oninput = event => {
    if (event.target.name === 'marks') label();
    event.target.setCustomValidity?.('');
    if (event.target.closest?.('#questions')) event.target.closest('section').querySelectorAll('[name]').forEach(c => c.setCustomValidity(''));
  };
  form.onsubmit = event => {
    if (event.submitter?.value === 'archive') return;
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
  };
})();
