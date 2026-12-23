const panel = document.getElementById('preview');
const buttons = [...document.querySelectorAll('[data-jump]')];
let current;
function show(id) {
  if (current) current.content.append(...panel.childNodes);
  current = document.getElementById(id);
  panel.append(current.content);
  for (const button of buttons) button.disabled = button.dataset.jump === id;
  panel.querySelector('h1').focus();
}
for (const button of buttons) button.onclick = () => show(button.dataset.jump);
panel.onsubmit = event => {
  event.preventDefault();
  if (event.submitter) show(event.submitter.value.slice(5));
};
panel.onclick = event => {
  if (event.target.closest('[data-dialog]')) location.assign(document.querySelector('.test-toolbar a').href);
};
show(buttons[0].dataset.jump);
