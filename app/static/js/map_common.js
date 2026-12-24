/* Shared map helpers (Leaflet + free OpenStreetMap tiles) */
window.RC = window.RC || {};
(function (RC) {
  RC.esc = function (value) {
    var d = document.createElement('div'); d.textContent = value == null ? '' : String(value); return d.innerHTML;
  };
  var SVG = {
    lost: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round"><circle cx="11" cy="11" r="6"/><line x1="20" y1="20" x2="15.5" y2="15.5"/></svg>',
    found: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="#fff" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>',
    point: '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="#fff" stroke-width="2.2" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>'
  };
  /* three different icons: orange magnifier = lost, teal tick = found, blue shield = recovery point */
  RC.icon = function (kind) {
    return L.divIcon({ className: 'rc-marker-wrap', iconSize: [30, 30], iconAnchor: [15, 15], popupAnchor: [0, -14],
      html: '<div class="rc-marker rc-' + kind + '">' + SVG[kind] + '</div>' });
  };
  RC.newMap = function (el, centre, tiles) {
    var map = L.map(el).setView(centre, 13);
    L.tileLayer(tiles || 'https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' }).addTo(map);
    return map;
  };
  RC.card = function (m) {
    var kind = m.kind === 'point' ? 'Recovery point' : (m.kind === 'lost' ? 'Lost' : 'Found');
    var html = '<div class="rc-pop"><strong>' + RC.esc(m.title) + '</strong><span class="rc-pop-kind rc-' + m.kind + '">' + kind + '</span>';
    html += '<div>' + RC.esc(m.location) + '</div>';
    if (m.category) html += '<div>' + RC.esc(m.category) + '</div>';
    if (m.when) html += '<div>' + RC.esc(m.when) + '</div>';
    if (m.phone) html += '<div>' + RC.esc(m.phone) + '</div>';
    if (m.ref) html += '<div class="rc-pop-ref">' + RC.esc(m.ref) + '</div>';
    if (m.kind === 'found' && m.url && !m.mine) html += '<a href="' + RC.esc(m.url) + '">This might be mine</a>';
    if (m.mine && m.kind !== 'point') html += '<a href="/status">See status</a>';
    return html + '</div>';
  };
  /* "centre on me": uses the browser location (no web service needed) */
  RC.locate = function (map, done) {
    if (!navigator.geolocation) return;
    navigator.geolocation.getCurrentPosition(function (p) {
      map.setView([p.coords.latitude, p.coords.longitude], 15);
      L.circleMarker([p.coords.latitude, p.coords.longitude], { radius: 8, color: '#2563eb', fillOpacity: .6 }).addTo(map).bindPopup('You are here');
      if (done) done(p.coords.latitude, p.coords.longitude);
    });
  };
})(window.RC);
