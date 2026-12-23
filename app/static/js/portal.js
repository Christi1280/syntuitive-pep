document.addEventListener('submit', event => {
  const button = event.submitter;
  const prompts = {
    unshare: 'Stop sharing with this class? Completed work will remain in history.',
    archive: event.target.id === 'builder'
      ? 'Archive this resource? Students will lose access and unsaved changes will be discarded.'
      : 'Archive this item and close it to new work?',
    remove: 'Remove access for this member?',
    revoke: location.pathname === '/admin' ? 'Remove school access and return this account to the teacher role?' : 'Close this class code to new requests?',
    rotate: 'Replace this code? The previous code will stop working.',
    release: 'Share these marks and feedback with the student?',
    toggle: 'Change access to this account and end current sessions?',
    content: 'Change availability of this resource for all learners?',
    appoint: 'Change this teacher to a school administrator?'
  };
  const message = event.target.querySelector('[name=deactivate]:checked')
    ? 'Deactivate your account and end all sessions?'
    : prompts[button?.value];
  if (message && !window.confirm(message)) event.preventDefault();
});
