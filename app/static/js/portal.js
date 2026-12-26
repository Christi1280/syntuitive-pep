document.addEventListener('submit', event => {
  const button = event.submitter;
  // The server is about to ask with exact numbers, so one question is enough.
  if (button?.hasAttribute('data-asks')) return;
  // The button's own label names the account or resource it changes.
  const label = button?.getAttribute('aria-label');
  const prompts = {
    unshare: 'Stop sharing with this class? Completed work will remain in history.',
    archive: event.target.id === 'builder'
      ? 'Archive this resource? Students will lose access and unsaved changes will be discarded.'
      : 'Archive this item and close it to new work?',
    remove: label && location.pathname === '/school' ? label + '?' : 'Remove access for this member?',
    suspend: label + '? Its classrooms close to teachers and students until you reactivate it. Nothing is deleted.',
    revoke: location.pathname === '/admin' ? label + '? They will lose school access and return to the teacher role.' : 'Close this class code to new requests?',
    rotate: 'Replace this code? The previous code will stop working.',
    release: location.pathname === '/school'
      ? label + '? They leave your classrooms and are logged out. The account stays paused until a guardian agrees. Their work is kept.'
      : 'Share these marks and feedback with the student?',
    toggle: label + (label?.startsWith('Disable') ? '? They will be signed out and cannot log in.' : '? They will be able to log in again.'),
    content: label + (label?.startsWith('Withdraw') ? button.dataset.kind === 'tests'
      ? '? Nobody can start it and unfinished attempts close. Finished attempts keep their results and solutions.'
      : '? Nobody can study it. Past rounds stay in history.' : '? Every learner will be able to start it.'),
    recover: location.pathname === '/school' ? 'Sign this student out and create a new password link?' : '',
    appoint: 'Change this teacher to a school administrator?'
  };
  const message = event.target.querySelector('[name=deactivate]:checked')
    ? 'Deactivate your account and end all sessions?'
    : prompts[button?.value];
  if (message && !window.confirm(message)) event.preventDefault();
});
