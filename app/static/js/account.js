document.getElementById('show-password')?.addEventListener('change', event => {
  document.querySelector('[name=password]').type = event.target.checked ? 'text' : 'password';
});
