// Local controls never change server authorization or save state.
const directory = document.querySelector('[data-directory]');
if (directory) {
  const [query,grade,status] = directory.querySelectorAll('input,select');
  let limit = 20;
  function filter() {
    let count = 0;
    for (const row of document.querySelectorAll('#rooms article')) {
      row.hidden = Boolean((grade.value && row.dataset.grade !== grade.value) ||
        (status.value && row.dataset.status !== status.value) ||
        !row.textContent.toLowerCase().includes(query.value.trim().toLowerCase()) || ++count > limit);
    }
    document.querySelector('#room-empty').hidden = count > 0;
    document.querySelector('#more-rooms').hidden = count <= limit;
  }
  directory.oninput = () => { limit = 20; filter(); };
  document.querySelector('#more-rooms').onclick = () => { limit += 20; filter(); };
  filter();
}

const marking = document.querySelector('#marks');
if (marking) {
  const panels = [...marking.querySelectorAll('#responses section')];
  const buttons = [...marking.querySelectorAll('.outline button')];
  const fields = panels.map(panel => panel.querySelector('input'));
  function select(i) {
    panels.forEach((panel,j) => {
      panel.hidden = i !== j;
      buttons[j].setAttribute('aria-current',String(i===j));
    });
  }
  function summarize() {
    let remaining=0, pending=0, awarded=0;
    fields.forEach((input,i) => {
      const valid = input.value!=='' && input.validity.valid;
      if (valid) awarded += input.valueAsNumber;
      else { remaining++; pending += Number(input.max); }
      buttons[i].textContent = buttons[i].dataset.label+' · '+(valid ? input.value+'/'+input.max : 'Unmarked');
    });
    const graded = Number(marking.dataset.total)-pending;
    const earned = Number(marking.dataset.auto)+awarded;
    document.querySelector('#manual-points').textContent = 'Manual · '+awarded+' awarded';
    document.querySelector('#remaining').textContent = remaining+' remaining of '+fields.length;
    document.querySelector('#provisional').textContent = graded ? 'Provisional · '+earned+'/'+graded+' ('+Math.round(1000*earned/graded)/10+'%)' : 'No graded marks yet';
    marking.querySelector('[value=finalize]').disabled = remaining>0;
  }
  buttons.forEach((button,i) => button.onclick=()=>{select(i);fields[i].focus();});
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
    panels.forEach((panel,i)=>{
      panel.hidden = index!==i;
      nav.children[i].setAttribute('aria-pressed',String(i===index));
    });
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

document.addEventListener('click',event=>{
  for (const menu of document.querySelectorAll('.more[open]'))
    if (!menu.contains(event.target)) menu.open=false;
});
document.addEventListener('keydown',event=>{
  if (event.key==='Escape') for (const menu of document.querySelectorAll('.more[open]')) {
    menu.open=false;
    menu.querySelector('summary').focus();
  }
});
// Keep the originating filters for direct marking and profile links.
for (const link of document.querySelectorAll('a[href^="/mark/"],a[href*="?student="]')) {
  const target = new URL(link.href);
  target.searchParams.set('back',location.pathname+location.search);
  link.setAttribute('href',target.pathname+target.search);
}
const back = new URLSearchParams(location.search).get('back');
if (back && /^\/(dashboard|classrooms\/\d+)(\?|$)/.test(back)) {
  const link = document.querySelector('[data-return]');
  if (link) { link.href=back; link.textContent='← Back to list'; }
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
if (sorter) sorter.onchange=()=>{
  const rows=[...document.querySelectorAll('[data-learner]')];
  if (!rows.length) return;
  const key=sorter.value;
  rows.sort((a,b)=>key==='name'? a.dataset.learner.localeCompare(b.dataset.learner) : b.dataset[key]-a.dataset[key]);
  rows[0].parentNode.append(...rows);
  finder.oninput();
};
const memberSearch=document.getElementById('member-search');
if (memberSearch) {
  const more=document.getElementById('member-more');
  const rows=[...document.querySelectorAll('#students [data-name]')];
  let limit=15;
  function showMembers() {
    let n=0;
    for (const row of rows) row.hidden=!row.dataset.name.toLowerCase().includes(memberSearch.value.trim().toLowerCase()) || ++n>limit;
    more.hidden=n<=limit;
    document.getElementById('member-none').hidden=n>0||!rows.length;
  }
  more.onclick=()=>{limit+=15;showMembers();};
  memberSearch.oninput=()=>{limit=15;showMembers();};
  showMembers();
}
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
}

// Classroom changes invalidate dependent choices before the form auto-submits.
document.querySelector('form.auto select[name="room"]')?.addEventListener('change', event => {
  for (const field of event.target.form.querySelectorAll('select:is([name=subject],[name=learner],[name=assessment])')) {
    field.selectedIndex = 0;
  }
});
