(function () {
  var form = document.getElementById('searchForm'); if (!form) return;
  var input = document.getElementById('searchInput'), list = document.getElementById('itemList'),
      count = document.getElementById('resultCount'), empty = document.getElementById('emptyMessage'),
      chips = document.getElementById('chips'), sortSel = document.getElementById('sortBy'),
      modal = document.getElementById('detailModal'), fields = ['category', 'colour', 'brand', 'date', 'status', 'location'];
  var map = null, layer = null, here = null, timer = null, facetsDone = false, items = [];
  var KEY = '<svg viewBox="0 0 24 24" width="40" height="40" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"><path d="M21 2l-2 2m-7.61 7.61a5.5 5.5 0 1 1-7.78 7.78 5.5 5.5 0 0 1 7.78-7.78zm0 0L15.5 7.5m0 0l3 3L22 7l-3-3m-3.5 3.5L19 4"/></svg>';

  function params() {
    var p = new URLSearchParams(); if (input.value.trim()) p.set('q', input.value.trim());
    fields.forEach(function (f) { var v = document.getElementById(f + 'Filter').value; if (v) p.set(f, v); });
    p.set('sort', sortSel.value); if (here) { p.set('lat', here[0]); p.set('lng', here[1]); }
    return p;
  }
  function fillFacets(f) {
    if (facetsDone) return; facetsDone = true;
    var map_ = { category: f.categories, colour: f.colours, brand: f.brands, location: f.locations };
    Object.keys(map_).forEach(function (k) {
      var sel = document.getElementById(k + 'Filter');
      map_[k].forEach(function (v) { var o = document.createElement('option'); o.value = v; o.textContent = v; sel.appendChild(o); });
    });
  }
  function shape(i) {
    var box = document.createElement('div'); box.className = 'item-image';
    if (i.image) { var img = document.createElement('img'); img.src = '/static/uploads/' + i.image; img.alt = i.title; img.style.cssText = 'width:100%;height:100%;object-fit:cover;border-radius:10px'; box.appendChild(img); return box; }
    var c = i.category.toLowerCase(), inner = document.createElement('div');
    if (c.indexOf('electronic') > -1) { box.classList.add('phone'); inner.className = 'phone-shape'; }
    else if (c.indexOf('bag') > -1) inner.className = 'bag-shape';
    else if (c.indexOf('wallet') > -1) inner.className = 'wallet-shape';
    else { inner.className = 'keys-shape'; inner.innerHTML = KEY; }
    box.appendChild(inner); return box;
  }
  function card(i) {
    var d = document.createElement('div'); d.className = 'item-card';
    d.appendChild(shape(i));
    var det = document.createElement('div'); det.className = 'item-details';
    var h = document.createElement('h3'); h.textContent = i.title + ' ';
    var s = document.createElement('span'); s.textContent = '(' + (i.status === 'recovered' ? (i.kind === 'lost' ? 'Recovered' : 'Handed over') : (i.kind === 'lost' ? 'Lost' : 'Found')) + ')'; if (i.kind === 'lost') s.className = 'lost'; h.appendChild(s);
    var p = document.createElement('p'); p.textContent = i.location + ' · ' + i.date + (i.distance_km != null ? ' · ' + i.distance_km + ' km' : '');
    det.appendChild(h); det.appendChild(p);
    if (input.value.trim()) { var m = document.createElement('div'); m.className = 'match'; m.textContent = 'Match ' + i.relevance + '%'; det.appendChild(m); }
    d.appendChild(det);
    var b = document.createElement('button'); b.className = 'view-button'; b.type = 'button'; b.textContent = 'View'; b.addEventListener('click', function () { open(i); });
    d.appendChild(b); return d;
  }
  function render(data) {
    items = data.items; list.innerHTML = '';
    data.items.forEach(function (i) { list.appendChild(card(i)); });
    count.textContent = data.count + (data.count === 1 ? ' item found' : ' items found');
    empty.hidden = data.count > 0; empty.textContent = data.suggestion || '';
    chips.innerHTML = '';
    data.applied.forEach(function (a) {
      var c = document.createElement('button'); c.type = 'button'; c.className = 'chip'; c.textContent = a.label + ' ×';
      c.addEventListener('click', function () { document.getElementById(a.key + 'Filter').value = ''; run(); }); chips.appendChild(c);
    });
    if (data.applied.length) { var all = document.createElement('button'); all.type = 'button'; all.className = 'chip chip-clear'; all.textContent = 'Clear all filters'; all.addEventListener('click', clearAll); chips.appendChild(all); }
    var u = data.understood || {}, bits = Object.keys(u).map(function (k) { return k + ': ' + (Array.isArray(u[k]) ? u[k].join(' ') : u[k]); });
    document.getElementById('understood').textContent = bits.length ? 'Understood: ' + bits.join(' · ') : '';
    plot(data.items);
  }
  function plot(rows) {
    if (!window.L) return; var el = document.getElementById('searchMap');
    if (!map) { map = RC.newMap(el, [+el.dataset.lat, +el.dataset.lng], el.dataset.tiles); layer = L.layerGroup().addTo(map); }
    layer.clearLayers(); var b = [];
    rows.forEach(function (i) { if (i.lat == null) return; L.marker([i.lat, i.lng], { icon: RC.icon(i.kind) }).bindPopup(RC.card(i)).addTo(layer); b.push([i.lat, i.lng]); });
    if (b.length) map.fitBounds(b, { padding: [20, 20], maxZoom: 15 });
  }
  function run() {
    fetch('/api/search?' + params().toString()).then(function (r) { return r.json(); }).then(function (data) { if (data.error) { count.textContent = data.error; return; } fillFacets(data.facets); render(data); });
  }
  function clearAll() { fields.forEach(function (f) { document.getElementById(f + 'Filter').value = ''; }); run(); }
  function open(i) {
    document.getElementById('modalTitle').textContent = i.title;
    document.getElementById('modalPlace').textContent = i.ref + ' · ' + i.location + ' · ' + i.date;
    document.getElementById('modalDescription').textContent = i.description;
    var btn = document.getElementById('interestedButton');
    btn.textContent = i.kind === 'found' ? "This might be mine" : 'I found this';
    btn.onclick = function () { location.href = i.kind === 'found' ? '/ownership?found_id=' + i.id : '/report/found'; };
    btn.style.display = i.status === 'recovered' ? 'none' : '';
    modal.hidden = false;
  }
  form.addEventListener('submit', function (e) { e.preventDefault(); run(); });
  input.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(run, 250); });      // updates without a page reload
  fields.forEach(function (f) { document.getElementById(f + 'Filter').addEventListener('change', run); });
  sortSel.addEventListener('change', run);
  document.getElementById('clearFilters').addEventListener('click', clearAll);
  ['closeModal', 'closeDetails'].forEach(function (id) { document.getElementById(id).addEventListener('click', function () { modal.hidden = true; }); });
  document.getElementById('useMyLocation').addEventListener('click', function () {
    if (!navigator.geolocation) return;
    navigator.geolocation.getCurrentPosition(function (p) { here = [p.coords.latitude, p.coords.longitude]; sortSel.value = 'distance'; run(); });
  });
  run();
})();