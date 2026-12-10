(function () {
  var dlg = document.getElementById('slotDialog'), book = document.getElementById('bookBtn');
  if (!dlg || !book) return;
  var day = document.getElementById('slotDay'), timeInput = document.getElementById('slotTimeInput'),
      confirm = document.getElementById('dlgConfirm'), groups = dlg.querySelectorAll('[data-day-group]');
  function showDay() {
    groups.forEach(function (g) { g.hidden = g.getAttribute('data-day-group') !== day.value; });
    timeInput.value = ''; confirm.disabled = true;
    dlg.querySelectorAll('.time-btn').forEach(function (b) { b.classList.remove('sel'); });
  }
  book.addEventListener('click', function () { showDay(); dlg.showModal(); });
  document.getElementById('dlgCancel').addEventListener('click', function () { dlg.close(); });
  day.addEventListener('change', showDay);
  dlg.querySelectorAll('.time-btn').forEach(function (b) {
    b.addEventListener('click', function () {
      dlg.querySelectorAll('.time-btn').forEach(function (x) { x.classList.remove('sel'); });
      b.classList.add('sel'); timeInput.value = b.getAttribute('data-time'); confirm.disabled = false;
    });
  });
  var log = document.getElementById('messages'); if (log) log.scrollTop = log.scrollHeight;
})();
