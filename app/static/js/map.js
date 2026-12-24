(function () {
  var el = document.getElementById('bigMap'); if (!el || !window.L) return;
  var map = RC.newMap(el, [+el.dataset.lat, +el.dataset.lng], el.dataset.tiles), layer = L.layerGroup().addTo(map);
  var form = document.getElementById('mapFilters'), count = document.getElementById('mapCount');
  function load() {
    var params = new URLSearchParams(new FormData(form)); var show = [];
    form.querySelectorAll('input[name=show]:checked').forEach(function (c) { show.push(c.value); });
    params.delete('show'); params.set('show', show.join(','));
    fetch('/api/map-data?' + params.toString()).then(function (r) { return r.json(); }).then(function (data) {
      layer.clearLayers(); var bounds = [];
      data.markers.concat(data.points).forEach(function (m) {
        L.marker([m.lat, m.lng], { icon: RC.icon(m.kind) }).bindPopup(RC.card(m)).addTo(layer); bounds.push([m.lat, m.lng]);
      });
      count.textContent = data.markers.length + ' report(s) and ' + data.points.length + ' recovery point(s) on the map';
      if (bounds.length && !load.fitted) { map.fitBounds(bounds, { padding: [30, 30], maxZoom: 15 }); load.fitted = true; }
    });
  }
  form.addEventListener('change', load); form.addEventListener('submit', function (e) { e.preventDefault(); load(); });
  document.getElementById('mapLocate').addEventListener('click', function () { RC.locate(map); });
  document.getElementById('mapReset').addEventListener('click', function () { form.reset(); load.fitted = false; load(); });
  load();
})();
