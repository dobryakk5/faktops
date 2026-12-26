(() => {
  const panel = document.querySelector('[data-catalog-filter]');
  if (!panel) return;
  const cards = [...document.querySelectorAll('[data-catalog-card]')];
  const sections = [...document.querySelectorAll('[data-catalog-domain]')];
  const fields = [...panel.querySelectorAll('select')];
  const search = panel.querySelector('input[type=search]');
  const normalize = s => s.toLocaleLowerCase('ru').replaceAll('ё','е').trim();
  function apply() {
    const terms = normalize(search.value).split(/\s+/).filter(Boolean);
    let count = 0;
    for (const card of cards) {
      card.hidden = !terms.every(t => normalize(card.dataset.search).includes(t)) ||
        !fields.every(f => !f.value || (card.dataset[f.name] || '').split(' ').includes(f.value));
      if (!card.hidden) count++;
    }
    for (const section of sections) section.hidden = !section.querySelector('[data-catalog-card]:not([hidden])');
    document.getElementById('catalog-count').textContent = 'Показано: ' + count + ' из ' + cards.length;
    document.getElementById('catalog-empty').hidden = count !== 0;
  }
  panel.addEventListener('input', apply);
  panel.addEventListener('change', apply);
  panel.querySelector('[data-catalog-reset]').addEventListener('click', () => {
    search.value = ''; fields.forEach(f => f.value = ''); apply(); search.focus();
  });
  const revealAnchor = () => {
    if (!location.hash) return;
    const target = document.getElementById(location.hash.slice(1));
    if (target && target.closest('[hidden]')) {
      search.value = ''; fields.forEach(f => f.value = ''); apply(); target.scrollIntoView();
    }
  };
  window.addEventListener('hashchange', revealAnchor);
  apply(); revealAnchor();
})();
