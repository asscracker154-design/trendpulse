const buttons = document.querySelectorAll('.nav-btn');

function show(id) {
  const btn = document.querySelector('.nav-btn[data-target="' + id + '"]');
  if (!btn) return false;
  buttons.forEach(b => b.classList.remove('active'));
  document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
  btn.classList.add('active');
  document.getElementById(id).classList.add('active');
  window.scrollTo(0, 0);
  return true;
}

buttons.forEach(btn => {
  btn.addEventListener('click', () => {
    show(btn.dataset.target);
    history.replaceState(null, '', '#' + btn.dataset.target);
  });
});

const start = location.hash.slice(1);
if (start) show(start);

function esc(s) {
  const d = document.createElement('div');
  d.textContent = s == null ? '' : String(s);
  return d.innerHTML;
}

function fmtTime(iso) {
  try {
    return new Date(iso).toLocaleString('en-US', {
      month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit'
    });
  } catch (e) { return iso; }
}

const SOURCE_LABEL = { ap: 'AP', livenewsnow: 'LivenewsNow', rcp_congress: 'RCP Congress' };

function renderSources(data) {
  const status = document.getElementById('sources-status');
  const cards = document.getElementById('source-cards');
  const list = document.getElementById('headline-list');
  const t = data.totals || { stories: 0, military: 0 };
  status.textContent = 'Last gather ' + fmtTime(data.gathered_at) + ' \u00b7 ' +
    t.stories + ' stories pulled \u00b7 ' + t.military + ' flagged military';
  cards.innerHTML = '';
  data.sources.forEach(src => {
    const card = document.createElement('div');
    card.className = 'card';
    const chip = src.status === 'ok' ? '<span class="chip ok">live</span>'
      : '<span class="chip blocked">' + esc(src.status) + '</span>';
    const note = src.note || src.error || '';
    card.innerHTML = '<h2>' + esc(src.name) + ' ' + chip + '</h2>' +
      '<p>' + esc(src.stories.length + ' stories this pull') + '</p>' +
      (note ? '<p class="srcnote">' + esc(note) + '</p>' : '');
    cards.appendChild(card);
  });
  let rows = [];
  data.sources.forEach(src => {
    src.stories.forEach(s => rows.push(Object.assign({ src: SOURCE_LABEL[src.id] || src.name }, s)));
  });
  rows.slice(0, 15).forEach(s => {
    const li = document.createElement('li');
    li.innerHTML = '<a href="' + esc(s.url) + '" target="_blank" rel="noopener">' + esc(s.title) + '</a>' +
      ' <span class="src">' + esc(s.src) + '</span>' +
      (s.military ? ' <span class="badge">military</span>' : '');
    list.appendChild(li);
  });
  if (!rows.length) {
    const li = document.createElement('li');
    li.textContent = 'No stories in the latest pull yet.';
    list.appendChild(li);
  }
}

function renderDashboard(data) {
  const el = document.getElementById('dash-gather');
  if (!el || !data.totals) return;
  el.textContent = 'Latest gather: ' + data.totals.stories + ' stories across AP, LivenewsNow and RCP Congress, ' +
    data.totals.military + ' flagged military. The picker (phase 3) ranks them next.';
}

fetch('data/latest.json')
  .then(r => { if (!r.ok) throw new Error(r.status); return r.json(); })
  .then(data => { renderSources(data); renderDashboard(data); })
  .catch(() => { /* keep the static placeholders if the data file is missing */ });
