(function () {
  var dz = document.getElementById('dropzone'), input = document.getElementById('fileInput'),
      thumbs = document.getElementById('thumbs'), MAX = 5, files = [];
  if (dz && input) {
    function sync() {
      var dt = new DataTransfer();
      files.forEach(function (f) { dt.items.add(f); });
      input.files = dt.files;
      thumbs.innerHTML = '';
      files.forEach(function (f, i) {
        var box = document.createElement('div'); box.className = 'thumb';
        var img = document.createElement('img'); img.src = URL.createObjectURL(f); img.alt = f.name;
        var btn = document.createElement('button'); btn.type = 'button'; btn.textContent = '×';
        btn.setAttribute('aria-label', 'Remove photo');
        btn.onclick = function () { files.splice(i, 1); sync(); };
        box.appendChild(img); box.appendChild(btn); thumbs.appendChild(box);
      });
    }
    function add(list) {
      Array.prototype.forEach.call(list, function (f) {
        if (/^image\/(jpeg|png)$/.test(f.type) && files.length < MAX) files.push(f);
      });
      sync();
    }
    dz.addEventListener('click', function () { input.click(); });
    dz.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); input.click(); } });
    input.addEventListener('change', function () { add(Array.prototype.slice.call(input.files)); });
    ['dragenter', 'dragover'].forEach(function (n) { dz.addEventListener(n, function (e) { e.preventDefault(); dz.classList.add('drag'); }); });
    ['dragleave', 'drop'].forEach(function (n) { dz.addEventListener(n, function (e) { e.preventDefault(); dz.classList.remove('drag'); }); });
    dz.addEventListener('drop', function (e) { add(e.dataTransfer.files); });
  }
  var desc = document.getElementById('description'), warn = document.getElementById('marksWarn');
  if (desc && warn) {
    desc.addEventListener('input', function () {
      warn.hidden = !/sticker|scratch|engrav|serial|dent|torn|stain|initials|imei/i.test(desc.value);
    });
  }

  /* AI category suggestion with its confidence; the user can always choose another category */
  var hint = document.getElementById('aiHint'), cat = document.getElementById('category'), box = document.getElementById('description');
  if (hint && cat && box) {
    var touched = false, timer = null;
    cat.addEventListener('change', function () { touched = true; });
    box.addEventListener('input', function () {
      clearTimeout(timer);
      timer = setTimeout(function () {
        if (box.value.trim().length < 4) { hint.textContent = ''; return; }
        fetch('/api/classify?text=' + encodeURIComponent(box.value)).then(function (r) { return r.json(); }).then(function (s) {
          if (s.confidence === 0) { hint.textContent = 'No category could be guessed. It will be saved as Other and checked by staff.'; return; }
          hint.textContent = 'AI suggestion: ' + s.category + ' (' + s.confidence + '% sure)' + (s.needs_review ? '. Low confidence, please check.' : '');
          if (!touched && !cat.value) cat.value = s.category;
        });
      }, 350);
    });
  }
})();