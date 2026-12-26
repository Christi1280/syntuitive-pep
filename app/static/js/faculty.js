// Local controls never change server authorization or save state.
const directory = document.querySelector('[data-directory]');
if (directory) {
  const {q:query,grade,status} = directory.elements;
  let limit = 20;
  function filter() {
    let count = 0;
    for (const row of document.querySelectorAll('#rooms article')) {
      row.hidden = Boolean((grade.value && row.dataset.grade !== grade.value) ||
        (status.value && row.dataset.status !== status.value) ||
        !row.querySelector('.room-name').textContent.toLowerCase().includes(query.value.trim().toLowerCase()) || ++count > limit);
    }
    const qualifier = status.value ? status.value.toLowerCase() + ' ' : '';
    document.getElementById('room-count').textContent = count + ' ' + qualifier + (count===1 ? 'classroom' : 'classrooms');
    document.querySelector('#room-empty').hidden = count > 0;
    document.querySelector('#more-rooms').hidden = count <= limit;
  }
  directory.onsubmit = event => event.preventDefault();
  directory.onreset = event => {
    event.preventDefault();
    query.value = grade.value = '';
    status.value = 'Active';
    directory.oninput();
  };
  directory.oninput = () => { limit = 20; filter(); };
  document.querySelector('#more-rooms').onclick = () => { limit += 20; filter(); };
  filter();
}

const marking = document.querySelector('#marks');
if (marking) {
  const panels = [...marking.querySelectorAll('#responses section')];
  const buttons = [...marking.querySelectorAll('.outline button')];
  const fields = panels.map(panel => panel.querySelector('input'));
  const errors = fields.map(input => {
    const note = document.createElement('small');
    note.className = 'mark-error';
    note.setAttribute('role','status');
    input.closest('label').after(note);
    return note;
  });
  function select(i) {
    panels.forEach((panel,j) => {
      panel.hidden = i !== j;
      buttons[j].setAttribute('aria-current',String(i===j));
    });
  }
  function summarize() {
    let remaining=0, awarded=0;
    fields.forEach((input,i) => {
      const valid = input.value!=='' && input.validity.valid;
      // An empty box is just unmarked. An impossible mark needs a reason beside it.
      errors[i].textContent = input.value!=='' && !valid || input.validity.badInput ? 'Enter a whole number from 0 to '+input.max+'.' : '';
      if (valid) awarded += input.valueAsNumber;
      else remaining++;
      const mark = document.createElement('small');
      mark.textContent = valid ? input.value+' / '+input.max : 'Unmarked';
      buttons[i].replaceChildren(buttons[i].dataset.label,mark);
      buttons[i].classList.toggle('done',valid);
      for (const quick of panels[i].querySelectorAll('.quick-marks button')) quick.setAttribute('aria-pressed',String(valid && quick.value===input.value));
    });
    const earned = Number(marking.dataset.auto)+awarded;
    document.querySelector('#manual-points').textContent = awarded;
    document.querySelector('#remaining').textContent = remaining ? remaining+' of '+fields.length+' left to mark' : 'Every response has a mark';
    document.querySelector('#provisional').textContent = earned+' / '+marking.dataset.total;
    marking.querySelector('[value=finalize]').disabled = remaining>0;
  }
  // One press covers most written marks. The number field still accepts typing.
  fields.forEach(input => {
    if (Number(input.max) > 6) return;
    const quick = document.createElement('div');
    quick.className = 'quick-marks';
    for (let points=0; points<=Number(input.max); points++) {
      const button = document.createElement('button');
      button.type = 'button';
      button.value = button.textContent = points;
      button.setAttribute('aria-label','Give '+points+(points===1 ? ' mark' : ' marks'));
      button.onclick = () => {
        input.value = points;
        input.dispatchEvent(new Event('input',{bubbles:true}));
      };
      quick.append(button);
    }
    input.closest('label').after(quick);
  });
  buttons.forEach((button,i) => button.onclick=()=>{select(i);fields[i].focus();});
  marking.addEventListener('invalid', event => {
    const index = fields.indexOf(event.target);
    if (index >= 0) select(index);
  }, true);
  marking.oninput = () => {
    const release = marking.querySelector('[value=release]');
    if (release) release.disabled=true;
    summarize();
  };
  select(Math.max(0,fields.findIndex(input=>!input.value)));
  summarize();
}

for (const group of document.querySelectorAll('[data-switch]')) {
  const panels = [...group.children];
  const nav = document.createElement('nav');
  nav.className = 'section-choice';
  nav.setAttribute('aria-label',group.dataset.switch);
  group.before(nav);
  const key = group.dataset.switch;
  function display() {
    const current = new URLSearchParams(location.search).get(key);
    const index = Math.max(0,panels.findIndex(panel=>panel.dataset.title===current));
    const currentFilter = document.querySelector('form.auto input[name="activity"]');
    if (key === 'activity' && currentFilter) currentFilter.value = panels[index].dataset.title;
    panels.forEach((panel,i)=>{
      panel.hidden = index!==i;
      nav.children[i].setAttribute('aria-pressed',String(i===index));
    });
    // Server-rendered page links do not know which panel is open.
    for (const link of group.querySelectorAll('.pages a')) {
      const url = new URL(link.href);
      url.searchParams.set(key,panels[index].dataset.title);
      link.href = url;
    }
    keepOrigin();
    document.querySelector('[data-find]')?.dispatchEvent(new Event('input'));
  }
  for (const panel of panels) {
    const button = document.createElement('button');
    button.className = 'button secondary';
    button.type = 'button';
    button.textContent = panel.dataset.title;
    button.onclick = () => {
      const url = new URL(location.href);
      url.searchParams.set(key,panel.dataset.title);
      history.pushState(null,'',url);
      display();
    };
    nav.append(button);
  }
  window.addEventListener('popstate',display);
  display();
}

// Open long action menus upwards if the row is near the viewport edge.
for (const menu of document.querySelectorAll('.more')) {
  menu.addEventListener('toggle', () => {
    if (!menu.open) return;
    const trigger = menu.querySelector('summary').getBoundingClientRect();
    const height = menu.querySelector('.menu-items').offsetHeight;
    menu.classList.toggle('above', trigger.top > height && innerHeight - trigger.bottom < height);
  });
}
// Keep the originating filters and open panel for direct marking and profile links.
function keepOrigin() {
  for (const link of document.querySelectorAll('a[href^="/mark/"],a[href*="?student="]')) {
    const target = new URL(link.href);
    target.searchParams.set('back',location.pathname+location.search);
    link.setAttribute('href',target.pathname+target.search);
  }
}
keepOrigin();
const back = new URLSearchParams(location.search).get('back');
if (back && /^\/(dashboard|classrooms\/\d+)(\?|$)/.test(back)) {
  const link = document.querySelector('[data-return]');
  if (link) { link.href=back; link.textContent='Back to list'; }
}

const finder = document.querySelector('#find-student');
if (finder) {
  const more = document.querySelector('#more-students');
  let limit=15;
  function results() {
    let count=0;
    const term=finder.value.toLowerCase().trim();
    for (const row of document.querySelectorAll('[data-learner]')) {
      row.hidden=!row.dataset.learner.toLowerCase().includes(term) || ++count>limit;
    }
    document.querySelector('#no-learners').hidden=count>0;
    more.hidden=count<=limit;
  }
  more.onclick=()=>{limit+=15;results();};
  finder.oninput=()=>{limit=15;results();};
  results();
}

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
for (const form of document.querySelectorAll('[data-update]')) {
  form.onsubmit=()=>confirm('Replace the version in this class? Unfinished work will close. Completed results stay in history.');
}
const sorter = document.getElementById('sort-student');
// Students who may need help come first. Those without a marked test follow by name.
const average = row => row.dataset.average ? Number(row.dataset.average) : Infinity;
if (sorter) sorter.onchange=()=>{
  const rows=[...document.querySelectorAll('[data-learner]')];
  if (!rows.length) return;
  const key=sorter.value;
  const byName = (a,b) => a.dataset.learner.localeCompare(b.dataset.learner);
  rows.sort((a,b)=>key==='name' ? byName(a,b) : key==='average' ?
    (average(a)===average(b) ? byName(a,b) : average(a)-average(b)) : b.dataset[key]-a.dataset[key]);
  rows[0].parentNode.append(...rows);
  finder.oninput();
};
sorter?.onchange();
function filterRows(key, selector, batch) {
  const search = document.getElementById(key + '-search');
  if (!search) return;
  const more = document.getElementById(key + '-more');
  const none = document.getElementById(key + '-none');
  const rows = document.querySelectorAll(selector);
  let limit = batch;
  function showRows() {
    const term = search.value.trim().toLowerCase();
    let count = 0;
    for (const row of rows) {
      row.hidden = !row.dataset.name.toLowerCase().includes(term) || ++count > limit;
    }
    more.hidden = count <= limit;
    none.hidden = count > 0;
  }
  more.onclick = () => { limit += batch; showRows(); };
  search.oninput = () => { limit = batch; showRows(); };
  showRows();
}
filterRows('member', '#students [data-name]', 15);
filterRows('draft', '#available [data-name]', 8);
for (const select of document.querySelectorAll('.faculty .filters select')) {
  const fit = () => {
    select.title=select.selectedOptions[0]?.text || '';
    const previous=select.parentElement.querySelector('.selection-note');
    previous?.remove();
    const measure=document.createElement('span');
    measure.className='selection-note';
    measure.textContent=select.title;
    select.parentElement.append(measure);
    if (measure.getBoundingClientRect().width<=select.clientWidth-36) measure.remove();
  };
  new ResizeObserver(fit).observe(select);
  select.addEventListener('change',fit);
  select.form?.addEventListener('reset', () => requestAnimationFrame(fit));
}

// Classroom changes invalidate dependent choices before the form auto-submits.
document.querySelector('form.auto select[name="room"]')?.addEventListener('change', event => {
  for (const field of event.target.form.querySelectorAll('select:is([name=subject],[name=learner],[name=assessment])')) {
    field.selectedIndex = 0;
  }
});

// Short administration lists filter in place.
const listFinder = document.querySelector('[data-find]');
if (listFinder) listFinder.oninput = () => {
  const term = listFinder.value.trim().toLowerCase();
  let count = 0;
  for (const row of document.querySelectorAll('[data-row]')) {
    row.hidden = !row.dataset.row.toLowerCase().includes(term);
    if (!row.hidden && !row.closest('[data-title][hidden]')) count++;
  }
  document.querySelector('[data-none]').hidden = count>0;
};
