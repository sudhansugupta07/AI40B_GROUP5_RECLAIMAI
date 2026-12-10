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
})();
