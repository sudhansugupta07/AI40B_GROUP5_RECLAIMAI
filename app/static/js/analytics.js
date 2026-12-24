(function () {
  var el = document.getElementById('heatMap'); if (!el || !window.L) return;
  var map = RC.newMap(el, [+el.dataset.lat, +el.dataset.lng], el.dataset.tiles);
  var points = JSON.parse(el.dataset.points || '[]');
  if (points.length && L.heatLayer) {
    L.heatLayer(points, { radius: 28, blur: 22, maxZoom: 15 }).addTo(map);
    map.fitBounds(points.map(function (p) { return [p[0], p[1]]; }), { padding: [30, 30], maxZoom: 15 });
  }
})();
