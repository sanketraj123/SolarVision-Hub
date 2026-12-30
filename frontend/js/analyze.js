const map = L.map('map').setView([18.5204, 73.8567], 15);
L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', {
  maxZoom: 19,
  attribution: 'Tiles © Esri',
}).addTo(map);
L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
  maxZoom: 19,
  opacity: 0.24,
  attribution: '© OpenStreetMap contributors',
}).addTo(map);

const drawn = new L.FeatureGroup().addTo(map);
new L.Control.Draw({
  edit: { featureGroup: drawn },
  draw: { circle: false, circlemarker: false, marker: false, polyline: false },
}).addTo(map);

let selectedArea = 0;
let selectedName = 'Selected Rooftop';
let selectedLat = 18.5204;
let selectedLon = 73.8567;
let marker = null;
let buildingLayer = null;
let solarAreaLayer = null;
let current = null;
let suggestTimer = null;

const PRESET_LOCATIONS = [
  { display_name: 'Pune, Maharashtra, India', latitude: 18.5204, longitude: 73.8567 },
  { display_name: 'Akurdi, Pimpri-Chinchwad, Pune, Maharashtra, India', latitude: 18.6486, longitude: 73.7647 },
  { display_name: 'Mumbai, Maharashtra, India', latitude: 19.076, longitude: 72.8777 },
  { display_name: 'Bengaluru, Karnataka, India', latitude: 12.9716, longitude: 77.5946 },
  { display_name: 'New Delhi, Delhi, India', latitude: 28.6139, longitude: 77.209 },
  { display_name: 'Hyderabad, Telangana, India', latitude: 17.385, longitude: 78.4867 },
];

const locInput = document.getElementById('locInput');
const suggestionsBox = document.getElementById('locationSuggestions');
locInput.value = localStorage.getItem('solarLocation') || 'Pune, Maharashtra';

function areaOf(points) {
  const lat0 = (points.reduce((s, p) => s + p.lat, 0) / points.length) * (Math.PI / 180);
  const R = 6378137;
  let total = 0;
  for (let i = 0; i < points.length; i++) {
    const p = points[i];
    const q = points[(i + 1) % points.length];
    const x1 = R * (p.lng * (Math.PI / 180)) * Math.cos(lat0);
    const y1 = R * (p.lat * (Math.PI / 180));
    const x2 = R * (q.lng * (Math.PI / 180)) * Math.cos(lat0);
    const y2 = R * (q.lat * (Math.PI / 180));
    total += x1 * y2 - x2 * y1;
  }
  return Math.abs(total / 2);
}

function choose(layer, name) {
  drawn.clearLayers();
  drawn.addLayer(layer);
  const pts = layer.getLatLngs()[0];
  selectedArea = areaOf(pts);
  selectedName = name;
  const center = layer.getBounds ? layer.getBounds().getCenter() : map.getCenter();
  selectedLat = center.lat;
  selectedLon = center.lng;

  if (solarAreaLayer) {
    map.removeLayer(solarAreaLayer);
    solarAreaLayer = null;
  }
  if (document.getElementById('solarAreaLayer')?.checked && pts.length >= 3) {
    solarAreaLayer = L.polygon(pts, {
      color: '#16a34a',
      weight: 1.5,
      dashArray: '4 4',
      fillOpacity: 0.14,
      interactive: false,
    }).addTo(map);
  }

  document.getElementById('selected').innerHTML =
    `<b>${escapeHtml(name)}</b><br>` +
    `Measured area: ${formatArea(selectedArea)}<br>` +
    `<button class="btn btn-primary" style="margin-top:10px" onclick="runAnalysis()">Run Solar Analysis</button>`;
}

map.on(L.Draw.Event.CREATED, (e) => choose(e.layer, 'Drawn Rooftop'));
map.on(L.Draw.Event.EDITED, (e) => {
  e.layers.eachLayer((layer) => choose(layer, selectedName || 'Drawn Rooftop'));
});

document.getElementById('roofLayer')?.addEventListener('change', (e) => {
  if (!buildingLayer) return;
  if (e.target.checked) buildingLayer.addTo(map);
  else map.removeLayer(buildingLayer);
});

document.getElementById('solarAreaLayer')?.addEventListener('change', (e) => {
  if (!solarAreaLayer) return;
  if (e.target.checked) solarAreaLayer.addTo(map);
  else map.removeLayer(solarAreaLayer);
});

function renderSuggestions(items, tag = 'Result') {
  if (!items || !items.length) {
    suggestionsBox.style.display = 'none';
    suggestionsBox.innerHTML = '';
    return;
  }
  suggestionsBox.innerHTML = items
    .map(
      (item, idx) =>
        `<button type="button" class="suggestion-item" data-idx="${idx}">` +
        `<span>${escapeHtml(item.display_name)}</span>` +
        `<small>${escapeHtml(tag)}</small>` +
        `</button>`
    )
    .join('');
  suggestionsBox.querySelectorAll('.suggestion-item').forEach((btn) => {
    btn.addEventListener('click', () => {
      const chosen = items[Number(btn.dataset.idx)];
      suggestionsBox.style.display = 'none';
      locInput.value = chosen.display_name;
      focusMapLocation(chosen.latitude, chosen.longitude, chosen.display_name);
    });
  });
  suggestionsBox.style.display = 'block';
}

locInput.addEventListener('focus', () => {
  if (locInput.value.trim().length < 2) {
    renderSuggestions(PRESET_LOCATIONS, 'Preset');
  }
});

locInput.addEventListener('input', () => {
  const q = locInput.value.trim();
  clearTimeout(suggestTimer);
  if (q.length < 2) {
    renderSuggestions(PRESET_LOCATIONS, 'Preset');
    return;
  }
  suggestTimer = setTimeout(async () => {
    try {
      const res = await apiFetch(`/api/location/suggest?q=${encodeURIComponent(q)}`);
      renderSuggestions(res.suggestions || [], 'OSM');
    } catch {
      suggestionsBox.style.display = 'none';
    }
  }, 320);
});

locInput.addEventListener('keydown', (e) => {
  if (e.key === 'Enter') {
    e.preventDefault();
    suggestionsBox.style.display = 'none';
    searchLocation();
  }
});

document.addEventListener('click', (e) => {
  if (!e.target.closest('.search-wrap')) {
    suggestionsBox.style.display = 'none';
  }
});

async function focusMapLocation(lat, lon, displayName) {
  selectedLat = Number(lat);
  selectedLon = Number(lon);
  map.setView([selectedLat, selectedLon], 17);
  if (marker) map.removeLayer(marker);
  marker = L.marker([selectedLat, selectedLon])
    .addTo(map)
    .bindPopup(escapeHtml(displayName))
    .openPopup();
  localStorage.setItem('solarLocation', displayName);
  await loadBuildings(selectedLat, selectedLon);
}

function selectPresetLocation(name) {
  suggestionsBox.style.display = 'none';
  locInput.value = name;
  searchLocation();
}

function onRadiusChange() {
  if (selectedLat && selectedLon) {
    loadBuildings(selectedLat, selectedLon);
  }
}

function useMyLocation() {
  if (!navigator.geolocation) {
    alert('Geolocation is not supported by your browser.');
    return;
  }
  const gpsBtn = document.getElementById('gpsBtn');
  gpsBtn.disabled = true;
  gpsBtn.textContent = 'Locating…';
  navigator.geolocation.getCurrentPosition(
    async (pos) => {
      const { latitude, longitude } = pos.coords;
      const label = `Current Location (${latitude.toFixed(4)}, ${longitude.toFixed(4)})`;
      locInput.value = label;
      await focusMapLocation(latitude, longitude, label);
      gpsBtn.disabled = false;
      gpsBtn.textContent = 'My Location';
    },
    (err) => {
      alert('Unable to fetch GPS location: ' + err.message);
      gpsBtn.disabled = false;
      gpsBtn.textContent = 'My Location';
    },
    { enableHighAccuracy: true, timeout: 10000 }
  );
}

async function searchLocation() {
  const q = locInput.value.trim();
  if (!q) return;
  suggestionsBox.style.display = 'none';
  const btn = document.getElementById('searchBtn');
  btn.disabled = true;
  btn.textContent = 'Searching…';

  try {
    const data = await apiFetch('/api/location', {
      method: 'POST',
      body: JSON.stringify({ location: q }),
    });
    await focusMapLocation(data.latitude, data.longitude, data.display_name);
  } catch (e) {
    document.getElementById('source').innerHTML =
      `<span class="estimate">Location search failed.</span> ${escapeHtml(e.message)}. You can still use the map and draw manually.`;
  } finally {
    btn.disabled = false;
    btn.textContent = 'Search';
  }
}

async function loadBuildings(lat, lon) {
  if (buildingLayer) {
    map.removeLayer(buildingLayer);
    buildingLayer = null;
  }
  const radius = Number(document.getElementById('radiusSelect')?.value || 1000);
  document.getElementById('source').textContent = `Loading real building footprints (${radius} m radius) from OpenStreetMap…`;
  try {
    const data = await apiFetch(
      `/api/buildings?lat=${encodeURIComponent(lat)}&lon=${encodeURIComponent(lon)}&radius=${encodeURIComponent(radius)}`
    );
    if (!data.available) {
      throw new Error(data.message || 'Building service unavailable');
    }
    const layers = [];
    (data.buildings || []).forEach((b) => {
      if (!b.points || b.points.length < 3) return;
      const poly = L.polygon(b.points, { color: '#f59e0b', weight: 1, fillOpacity: 0.12 });
      poly.on('click', () => choose(poly, b.name || 'OpenStreetMap Building'));
      layers.push(poly);
    });
    buildingLayer = L.layerGroup(layers);
    if (document.getElementById('roofLayer')?.checked !== false) {
      buildingLayer.addTo(map);
    }
    document.getElementById('source').innerHTML =
      `<span class="live">LIVE</span> OpenStreetMap (${radius} m): ${layers.length} building footprints loaded. Click a building or draw your own rooftop.`;
  } catch (e) {
    document.getElementById('source').innerHTML =
      '<span class="estimate">Building service unavailable.</span> Satellite map remains active; draw a rooftop manually.';
  }
}

async function runAnalysis() {
  if (selectedArea < 10) {
    alert('Select a building or draw a rooftop first.');
    return;
  }
  document.getElementById('result').innerHTML =
    '<div class="panel"><b>Calculating…</b><p class="muted">Fetching solar-resource data for the selected map location.</p></div>';

  const center = map.getCenter();
  const panelWattage = Number(document.getElementById('panelWattageSelect')?.value || 550);
  const tariffRate = Number(document.getElementById('tariffSelect')?.value || 8);

  try {
    current = await apiFetch('/api/analyze', {
      method: 'POST',
      body: JSON.stringify({
        name: selectedName,
        location: locInput.value.trim() || localStorage.getItem('solarLocation') || 'Selected Location',
        latitude: selectedLat || center.lat,
        longitude: selectedLon || center.lng,
        roof_area_m2: selectedArea,
        panel_wattage_w: panelWattage,
        electricity_rate_inr: tariffRate,
      }),
    });
    window.current = current;

    document.getElementById('result').innerHTML =
      `<div class="panel resultbox">` +
      `<h2>Solar Analysis Result</h2>` +
      `<div class="result-grid">` +
      `<div>Roof Area<b>${formatArea(current.roof)}</b></div>` +
      `<div>Usable Area<b>${formatArea(current.usable)}</b></div>` +
      `<div>System Size<b>${Number(current.kwp).toFixed(1)} kWp</b></div>` +
      `<div>Panels<b>${current.panels} (${panelWattage} W)</b></div>` +
      `<div>Annual Energy<b>${formatEnergy(current.annual)}</b></div>` +
      `<div>Annual Savings<b>${formatMoney(current.savings)}</b></div>` +
      `<div>Payback<b>${Number(current.payback).toFixed(1)} years</b></div>` +
      `<div>CO₂ Avoided<b>${(Number(current.co2) / 1000).toFixed(1)} t/yr</b></div>` +
      `</div>` +
      `<p class="footer-note"><b>Solar resource:</b> ${escapeHtml(current.solarStatus)}. <b>Assumptions:</b> 80% usable area, 0.15 kWp/m² estimated rooftop capacity, ${panelWattage} W panels, capacity based on complete panels, 80% performance ratio, ₹${tariffRate}/kWh, ₹55,000/kWp, 0.82 kg CO₂/kWh.</p>` +
      `<button class="btn btn-dark" id="saveProjectBtn" onclick="saveProject()">Save Project</button>` +
      `</div>`;
  } catch (e) {
    document.getElementById('result').innerHTML =
      `<div class="panel error" style="display:block">${escapeHtml(e.message)}</div>`;
  }
}

async function saveProject() {
  if (!current) return;
  const btn = document.getElementById('saveProjectBtn');
  if (btn) {
    btn.disabled = true;
    btn.textContent = 'Saving…';
  }
  try {
    await apiFetch('/api/projects', {
      method: 'POST',
      body: JSON.stringify(current),
    });
    alert('Project saved successfully. Opening Reports.');
    window.location.href = '/pages/reports.html';
  } catch (e) {
    alert('Could not save project: ' + e.message);
    if (btn) {
      btn.disabled = false;
      btn.textContent = 'Save Project';
    }
  }
}

syncUserProfile().then(() => searchLocation());
