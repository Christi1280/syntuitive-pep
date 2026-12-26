const search = document.querySelector('#paper-query');
const topics = document.querySelector('#paper-topic');
const papers = [...document.querySelectorAll('[data-topics]')].map(node => ({
  node, tags: JSON.parse(node.dataset.topics)
}));
for (const tag of [...new Set(papers.flatMap(p => p.tags))].sort()) topics.add(new Option(tag, tag));
function filterPapers() {
  const query = search.value.trim().toLowerCase();
  let count = 0;
  for (const {node,tags} of papers) {
    node.hidden = Boolean(topics.value && !tags.includes(topics.value)) ||
      !(node.textContent + ' ' + tags.join(' ')).toLowerCase().includes(query);
    if (!node.hidden) count++;
  }
  const none = document.querySelector('#no-papers');
  if (none) none.hidden = count > 0;
  const total = document.querySelector('#papers-title span');
  total.textContent = count;
  total.setAttribute('aria-label',count + ' available');
}
search.oninput = topics.onchange = filterPapers;
