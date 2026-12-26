document.addEventListener('submit', event => {
  const button = event.submitter;
  // The button's own label names the account or resource it changes.
  const label = button?.getAttribute('aria-label');
  const prompts = {
    unshare: 'Stop sharing with this class? Completed work will remain in history.',
    archive: event.target.id === 'builder'
      ? 'Archive this resource? Students will lose access and unsaved changes will be discarded.'
      : 'Archive this item and close it to new work?',
    remove: 'Remove access for this member?',
    revoke: location.pathname === '/admin' ? label + '? They will lose school access and return to the teacher role.' : 'Close this class code to new requests?',
    rotate: 'Replace this code? The previous code will stop working.',
    release: 'Share these marks and feedback with the student?',
    toggle: label + (label?.startsWith('Disable') ? '? They will be signed out and cannot log in.' : '? They will be able to log in again.'),
    content: label + (label?.startsWith('Withdraw') ? '? No learner will be able to start it.' : '? Every learner will be able to start it.'),
    recover: location.pathname === '/school' ? 'Sign this student out and create a new password link?' : '',
    appoint: 'Change this teacher to a school administrator?'
  };
  const message = event.target.querySelector('[name=deactivate]:checked')
    ? 'Deactivate your account and end all sessions?'
    : prompts[button?.value];
  if (message && !window.confirm(message)) event.preventDefault();
});
