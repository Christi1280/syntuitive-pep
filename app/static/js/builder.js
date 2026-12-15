(() => {
  const form = document.querySelector('#builder');
  const list = document.querySelector('#questions');
  const {draft, subjects, topics} = JSON.parse(document.querySelector('#config').textContent);
  const grade = form.elements.grade;
  const subject = form.elements.subject;
  function setSubjects() {
    subject.replaceChildren(...subjects[grade.value].map(key => new Option(key.replace('-', ' '), key)));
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
    [...list.children].forEach((node,i) => node.querySelector('h2').textContent = 'Question ' + (i+1));
  }
  function add(item={}) {
    const node = document.querySelector('#question').content.firstElementChild.cloneNode(true);
    const input = key => node.querySelector('[name='+key+']');
    updateTopics(input('topic'));
    for (const control of node.querySelectorAll('[name]'))
      if (Object.hasOwn(item, control.name)) control.value = item[control.name];
    input('kind').onchange = () => {
      const kind = input('kind').value;
      input('choices').parentElement.hidden = !['multiple','choice'].includes(kind);
      input('rubric').parentElement.hidden = kind !== 'written';
      node.querySelector('.hint').textContent = ({
        written:'Example response', choice:'Correct choice number, starting at 1',
        multiple:'Correct numbers separated by commas · partial credit subtracts wrong selections',
        boolean:'Answer · true or false'
      })[kind] || 'Accepted answers separated by |';
    };
    input('kind').onchange();
    node.onclick = event => {
      const action = event.target.dataset.op;
      if (action === 'remove' && list.children.length > 1) node.remove();
      if (action === 'up' && node.previousElementSibling) node.previousElementSibling.before(node);
      if (action === 'down' && node.nextElementSibling) node.nextElementSibling.after(node);
      label();
    };
    list.append(node);
    label();
  }
  if (draft) grade.value = draft.grade;
  setSubjects();
  if (draft) {
    for (const field of ['subject','minutes','title','description','instructions'])
      form.elements[field].value = draft[field];
    draft.questions.forEach(add);
  } else add();
  document.querySelector('#add').onclick = () => { add(); list.lastChild.querySelector('input').focus(); };
  form.onsubmit = () => {
    const data = {};
    for (const key of ['subject','grade','minutes','title','description','instructions'])
      data[key] = form.elements[key].value;
    data.grade = Number(data.grade);
    data.minutes = Number(data.minutes);
    data.questions = [...list.children].map(node => Object.fromEntries(
      [...node.querySelectorAll('[name]')].map(c => [c.name, c.name === 'marks' ? Number(c.value) : c.value])));
    form.elements.data.value = JSON.stringify(data);
  };
})();
