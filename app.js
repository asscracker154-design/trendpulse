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
