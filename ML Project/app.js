(() => {
  'use strict';

  const $ = (id) => document.getElementById(id);
  const canvas = $('trajectoryCanvas');
  const ctx = canvas.getContext('2d');
  const toast = $('toast');
  let environment = null;
  let location = null;
  let selectedClass = null;
  let selectedMode = null;
  let simulationFeatures = { smoothness: .62, variation: .34 };
  let currentPoints = [];
  let map = null;
  let mapMarker = null;
  let toastTimer;
  let selectedPlace = null;
  let suggestionTimer = null;
  let suggestionRequest = 0;

  async function api(path, options = {}) {
    const response = await fetch(path, {
      ...options,
      headers: { 'Content-Type': 'application/json', ...(options.headers || {}) }
    });
    const body = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(body.error?.message || `Request failed (${response.status}).`);
    return body;
  }

  function notify(message, isError = false) {
    toast.textContent = message;
    toast.classList.toggle('toast-error', isError);
    toast.classList.add('show');
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(() => toast.classList.remove('show'), 3200);
  }

  function setBusy(button, busy, label) {
    button.disabled = busy;
    button.setAttribute('aria-busy', String(busy));
    if (label) button.dataset.originalLabel ||= button.textContent.trim();
    button.classList.toggle('busy', busy);
  }

  function dims() {
    const rect = canvas.getBoundingClientRect();
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = Math.max(rect.width, 1), h = Math.max(rect.height, 1);
    if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) {
      canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr);
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    return { w, h };
  }

  function draw(points = currentPoints) {
    currentPoints = points;
    const { w, h } = dims();
    ctx.clearRect(0, 0, w, h);
    const left = 7, right = w - 7, top = 10, bottom = h - 11;
    const reference = Array.from({ length: 41 }, (_, i) => {
      const x = i / 40;
      return { x, y: .5 - .25 * Math.sin(Math.PI * x) };
    });
    const plot = (items, color, width, dashed = false) => {
      if (!items.length) return;
      ctx.beginPath();
      items.forEach((p, i) => {
        const x = left + p.x * (right - left), y = top + (1 - p.y) * (bottom - top);
        i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
      });
      ctx.strokeStyle = color; ctx.lineWidth = width; ctx.lineJoin = 'round'; ctx.lineCap = 'round';
      ctx.setLineDash(dashed ? [4, 5] : []);
      if (!dashed) { ctx.shadowColor = 'rgba(72,221,194,.32)'; ctx.shadowBlur = 8; }
      ctx.stroke(); ctx.shadowBlur = 0; ctx.setLineDash([]);
    };
    plot(reference, 'rgba(119,140,163,.68)', 1, true);
    if (!points.length) return;
    const fill = ctx.createLinearGradient(0, top, 0, bottom);
    fill.addColorStop(0, 'rgba(77,218,195,.18)'); fill.addColorStop(1, 'rgba(77,218,195,0)');
    ctx.beginPath();
    points.forEach((p, i) => {
      const x = left + p.x * (right - left), y = top + (1 - p.y) * (bottom - top);
      i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
    });
    ctx.lineTo(right, bottom); ctx.lineTo(left, bottom); ctx.closePath(); ctx.fillStyle = fill; ctx.fill();
    plot(points, '#5bdcc5', 2);
  }

  function updateRangeFill(input, value) {
    const pct = (value - Number(input.min)) / (Number(input.max) - Number(input.min)) * 100;
    const color = input.classList.contains('range-amber') ? '#efbb68' : '#54d8c1';
    input.style.background = `linear-gradient(to right,${color} 0%,${color} ${pct}%,#2a394c ${pct}%,#2a394c 100%)`;
  }

  function inputFeatures() {
    return {
      temperature: environment.temperature, humidity: environment.humidity,
      wind_speed: environment.wind_speed, elevation: environment.elevation,
      terrain: environment.terrain, atmosphere: environment.atmosphere
    };
  }

  async function classify(showMessage = false) {
    if (!environment) { notify('Choose a location before running classification.', true); return; }
    selectedClass = null; selectedMode = null;
    $('modeCards').innerHTML = '<div class="empty-probability">Select a class first.</div>';
    $('simulationScore').textContent = 'Trajectory output will appear here.';
    try {
      const result = await api('/api/predict', { method: 'POST', body: JSON.stringify({ features: inputFeatures() }) });
      const entries = Object.entries(result.probabilities).sort((a, b) => b[1] - a[1]);
      const predicted = entries[0];
      $('classMetric').textContent = '3 scores ready';
      $('classCards').replaceChildren(...entries.map(([name, probability], index) => {
        const card = document.createElement('button'); card.type = 'button'; card.className = 'selection-card class-card';
        card.setAttribute('aria-pressed', 'false'); card.dataset.className = name;
        const title = document.createElement('strong'); title.textContent = name;
        const note = document.createElement('small'); note.textContent = index === 0 ? 'Highest model probability' : 'Model probability';
        const score = document.createElement('b'); score.className = 'selection-score'; score.textContent = `${(probability * 100).toFixed(1)}%`;
        const track = document.createElement('span'); track.className = 'probability-track';
        const fill = document.createElement('i'); fill.style.width = `${probability * 100}%`; fill.className = `probability-fill fill-${index}`; track.append(fill);
        card.append(title, score, note, track);
        card.addEventListener('click', () => chooseClass(name));
        return card;
      }));
      if (showMessage) notify('Classifier output updated.');
    } catch (error) { $('classCards').textContent = error.message; notify(error.message, true); }
  }

  function demoFeatures() {
    if (!environment) return simulationFeatures;
    return {
      smoothness: Math.max(0, Math.min(1, 1 - environment.wind_speed / 60)),
      variation: Math.max(0, Math.min(1, environment.humidity / 100))
    };
  }

  async function chooseClass(name) {
    selectedClass = name; selectedMode = null;
    $('classMetric').textContent = name;
    $('classCards').querySelectorAll('.selection-card').forEach(card => {
      const active = card.dataset.className === name;
      card.classList.toggle('selected', active); card.setAttribute('aria-pressed', String(active));
    });
    $('modeCards').innerHTML = '<div class="empty-probability">Calculating illustrative mode scores…</div>';
    $('simulationScore').textContent = 'Select a mode to view its normalized trajectory.';
    try {
      const result = await api('/api/simulation/scores', { method: 'POST', body: JSON.stringify({ selected_class: name, features: demoFeatures() }) });
      $('modeCards').replaceChildren(...Object.entries(result.scores).map(([mode, score], index) => {
        const card = document.createElement('button'); card.type = 'button'; card.className = 'selection-card mode-card';
        card.dataset.mode = mode; card.setAttribute('aria-pressed', 'false');
        const title = document.createElement('strong'); title.textContent = mode;
        const note = document.createElement('small'); note.textContent = 'Illustrative score';
        const value = document.createElement('b'); value.className = 'selection-score'; value.textContent = `${score.toFixed(1)}`;
        card.append(title, value, note);
        card.addEventListener('click', () => { selectedMode = mode; runSimulation(); });
        return card;
      }));
    } catch (error) { $('modeCards').textContent = error.message; notify(error.message, true); }
  }

  function selectPlace(place) {
    selectedPlace = place;
    $('findAreaButton').disabled = false;
    $('locationMeta').textContent = `${place.name} · ${place.latitude.toFixed(4)}, ${place.longitude.toFixed(4)} · ${place.source || 'SELECTED LOCATION'} — press Find area`;
    if (map) {
      const latlng = [place.latitude, place.longitude];
      map.setView(latlng, Math.max(map.getZoom(), 12));
      if (!mapMarker) mapMarker = window.L.marker(latlng, { title: 'Selected location', alt: 'Selected location marker' }).addTo(map);
      else mapMarker.setLatLng(latlng);
    }
  }

  async function loadEnvironment(place) {
    location = place;
    environment = null; selectedClass = null; selectedMode = null;
    $('classMetric').textContent = 'Loading…';
    $('classCards').innerHTML = '<div class="empty-probability">Loading the location snapshot…</div>';
    $('modeCards').innerHTML = '<div class="empty-probability">Select a class first.</div>';
    $('simulationScore').textContent = 'Trajectory output will appear here.';
    draw([]);
    if (map) {
      const latlng = [place.latitude, place.longitude];
      map.setView(latlng, Math.max(map.getZoom(), 12));
      if (!mapMarker) mapMarker = window.L.marker(latlng, { title: 'Selected location', alt: 'Selected location marker' }).addTo(map);
      else mapMarker.setLatLng(latlng);
      const popup = document.createElement('div');
      popup.textContent = `${place.name} (${place.latitude.toFixed(5)}, ${place.longitude.toFixed(5)})`;
      mapMarker.bindPopup(popup).openPopup();
    }
    $('locationMeta').textContent = `${place.name} · ${place.latitude.toFixed(4)}, ${place.longitude.toFixed(4)} · ${place.source || 'SELECTED LOCATION'}`;
    $('environmentStatus').textContent = 'LOADING';
    $('environmentFoot').textContent = 'Loading live weather and elevation…';
    try {
      const response = await api('/api/environment', { method: 'POST', body: JSON.stringify({ location: place }) });
      environment = response.environment;
      $('classCards').innerHTML = '<div class="empty-probability">Updating class probabilities…</div>';
      $('envTemperature').textContent = `${environment.temperature} ${environment.units.temperature}`;
      $('envFeelsLike').textContent = `${environment.apparent_temperature} ${environment.units.temperature}`;
      $('envHumidity').textContent = `${environment.humidity} ${environment.units.humidity}`;
      $('envWind').textContent = `${environment.wind_speed} ${environment.units.wind_speed} / ${environment.wind_gusts} ${environment.units.wind_gusts}`;
      $('envWindDirection').textContent = `${environment.wind_direction}${environment.units.wind_direction}`;
      $('envConditions').textContent = environment.conditions;
      $('envAtmosphere').textContent = environment.atmosphere;
      $('envTerrain').textContent = environment.terrain;
      $('envPrecipitation').textContent = `${environment.precipitation} ${environment.units.precipitation}`;
      $('envCloud').textContent = `${environment.cloud_cover}%`;
      $('envPressure').textContent = `${environment.pressure} ${environment.units.pressure}`;
      $('envElevation').textContent = `${environment.elevation} ${environment.units.elevation}`;
      $('envUv').textContent = environment.uv_index;
      $('envSun').textContent = `${environment.sunrise?.split('T')[1] || '—'} / ${environment.sunset?.split('T')[1] || '—'}`;
      $('environmentStatus').textContent = environment.source_status;
      $('environmentFoot').textContent = `${environment.disclaimer} Weather: Open-Meteo · Elevation: Copernicus DEM · Updated ${new Date(environment.retrieved_at).toLocaleString()}`;
      await classify();
    } catch (error) {
      environment = null; $('environmentStatus').textContent = 'UNAVAILABLE';
      $('classMetric').textContent = 'Unavailable';
      $('classCards').innerHTML = '<div class="empty-probability">Location context could not be loaded.</div>';
      $('modeCards').innerHTML = '<div class="empty-probability">Choose a location before comparing modes.</div>';
      $('environmentFoot').textContent = error.message; notify(error.message, true);
    }
  }

  function renderChoices(places) {
    const host = $('locationChoices'); host.replaceChildren();
    for (const place of places) {
      const button = document.createElement('button'); button.type = 'button'; button.className = 'choice-button';
      button.setAttribute('role', 'option');
      const name = document.createElement('b'); name.textContent = place.name;
      const coords = document.createElement('small'); coords.textContent = `${place.latitude.toFixed(3)}, ${place.longitude.toFixed(3)}`;
      button.append(name, coords);
      button.addEventListener('click', () => { host.replaceChildren(); $('locationQuery').value = place.name; selectPlace(place); });
      host.append(button);
    }
  }

  async function searchPlace(event) {
    event.preventDefault();
    const raw = $('locationQuery').value.trim();
    const match = raw.match(/^\s*(-?\d+(?:\.\d+)?)\s*[, ]\s*(-?\d+(?:\.\d+)?)\s*$/);
    if (match) {
      try {
        const place = await api('/api/location/coordinates', { method: 'POST', body: JSON.stringify({ latitude: Number(match[1]), longitude: Number(match[2]) }) });
        $('locationChoices').replaceChildren(); selectedPlace = place; await loadEnvironment(place);
      } catch (error) { notify(error.message, true); }
      return;
    }
    if (!selectedPlace) { notify('Choose a suggestion or select a point on the map first.', true); return; }
    try {
      await loadEnvironment(selectedPlace);
    } catch (error) { notify(error.message, true); }
  }

  async function runSimulation() {
    if (!environment || !selectedClass || !selectedMode) { notify('Choose a location, class, and simulation mode first.', true); return; }
    $('modeCards').querySelectorAll('.mode-card').forEach(card => {
      const active = card.dataset.mode === selectedMode;
      card.classList.toggle('selected', active); card.setAttribute('aria-pressed', String(active));
    });
    try {
      const result = await api('/api/simulation', { method: 'POST', body: JSON.stringify({
        selected_class: selectedClass, mode: selectedMode,
        location_label: location.name,
        features: demoFeatures()
      }) });
      draw(result.points);
      const score = result.scores[result.selected_mode];
      $('simulationScore').textContent = `Illustrative ${result.selected_mode} illustrative score: ${score.toFixed(1)} · ${result.disclaimer}`;
      await loadHistory();
      $('chartStatus').textContent = `MODE ${result.selected_mode.toUpperCase()} · NORMALIZED`;
      notify('Illustrative simulation complete.');
    } catch (error) { notify(error.message, true); }
  }

  async function loadMetrics() {
    try {
      const metrics = await api('/api/model/metrics');
      $('evaluationStatus').textContent = `${metrics.test_rows} HELD-OUT ROWS`;
      const names = Object.keys(metrics.comparison);
      const table = document.createElement('table');
      table.innerHTML = '<thead><tr><th>Model</th><th>Accuracy</th><th>Precision</th><th>Recall</th><th>F1</th></tr></thead>';
      const body = document.createElement('tbody');
      for (const name of names) {
        const m = metrics.comparison[name]; const row = document.createElement('tr');
        [name, m.accuracy, m.precision_macro, m.recall_macro, m.f1_macro].forEach(value => { const cell = document.createElement('td'); cell.textContent = typeof value === 'number' ? `${(value * 100).toFixed(1)}%` : value; row.append(cell); });
        body.append(row);
      }
      table.append(body); $('metricsTable').replaceChildren(table);
      const confusion = document.createElement('div'); confusion.className = 'confusion-block';
      const caption = document.createElement('div'); caption.className = 'section-kicker'; caption.textContent = 'RANDOM FOREST CONFUSION MATRIX · ROWS ACTUAL / COLUMNS PREDICTED'; confusion.append(caption);
      const matrix = document.createElement('table');
      const head = document.createElement('thead'); const headRow = document.createElement('tr');
      ['Actual ↓ / Predicted →', ...metrics.class_labels].forEach(label => { const cell = document.createElement('th'); cell.textContent = label; headRow.append(cell); });
      head.append(headRow); matrix.append(head);
      const matrixBody = document.createElement('tbody');
      metrics.confusion_matrix.forEach((counts, rowIndex) => {
        const row = document.createElement('tr'); const label = document.createElement('td'); label.textContent = metrics.class_labels[rowIndex]; row.append(label);
        counts.forEach(count => { const cell = document.createElement('td'); cell.textContent = String(count); row.append(cell); });
        matrixBody.append(row);
      });
      matrix.append(matrixBody); confusion.append(matrix); $('metricsTable').append(confusion);
    } catch (_error) { $('evaluationStatus').textContent = 'NOT TRAINED'; }
  }

  async function loadHistory() {
    try {
      const result = await api('/api/history'); const host = $('historyList'); host.replaceChildren();
      if (!result.runs.length) { host.innerHTML = '<div class="empty-probability">No saved runs.</div>'; return; }
      for (const item of result.runs) {
        const row = document.createElement('div'); row.className = 'history-row';
        const details = document.createElement('span'); details.textContent = `${item.location_label} · ${item.selected_class} · ${item.selected_mode} · score ${item.demo_score} · ${new Date(`${item.created_at}Z`).toLocaleString()}`;
        const button = document.createElement('button'); button.className = 'text-button'; button.textContent = 'Delete'; button.type = 'button';
        button.addEventListener('click', async () => { try { await api(`/api/history/${item.id}`, { method: 'DELETE' }); await loadHistory(); } catch (error) { notify(error.message, true); } });
        row.append(details, button); host.append(row);
      }
    } catch (_error) { $('historyList').textContent = 'History is unavailable.'; }
  }

  async function clearHistory() {
    const result = await api('/api/history');
    await Promise.all(result.runs.map(item => api(`/api/history/${item.id}`, { method: 'DELETE' })));
    await loadHistory(); notify('History cleared.');
  }

  async function initializeMap() {
    if (!window.L) {
      $('map').innerHTML = '<div class="map-error">The map library did not load. Check your internet connection and reload the page.</div>';
      return;
    }
    map = window.L.map('map', { scrollWheelZoom: true }).setView([20.5937, 78.9629], 4);
    try {
      const config = await api('/api/map/config');
      window.L.tileLayer(config.tile_url, { maxZoom: 19, attribution: config.attribution }).addTo(map);
    } catch (error) {
      $('map').innerHTML = '<div class="map-error">Map settings could not be loaded. Reload the page or check the server.</div>';
      notify(error.message, true);
      return;
    }
    map.on('click', event => {
      const place = { name: 'Map selected point', latitude: event.latlng.lat, longitude: event.latlng.lng, source: 'MAP CLICK' };
      $('locationChoices').replaceChildren();
      $('locationQuery').value = `${place.latitude.toFixed(5)}, ${place.longitude.toFixed(5)}`;
      selectedPlace = place; selectPlace(place);
    });
    window.setTimeout(() => map.invalidateSize(), 100);
  }

  function locateUser() {
    if (!navigator.geolocation) { notify('This browser does not support location access.', true); return; }
    $('locateButton').disabled = true;
    navigator.geolocation.getCurrentPosition(async position => {
      try {
        const place = await api('/api/location/coordinates', { method: 'POST', body: JSON.stringify({
          latitude: position.coords.latitude, longitude: position.coords.longitude, name: 'My current location'
        }) });
        $('locationChoices').replaceChildren();
        $('locationQuery').value = `${place.latitude.toFixed(5)}, ${place.longitude.toFixed(5)}`;
      selectPlace(place);
      } catch (error) { notify(error.message, true); }
      finally { $('locateButton').disabled = false; }
    }, error => {
      const message = error.code === 1 ? 'Location permission was not granted.' : 'Could not read your location. You can search or click the map instead.';
      notify(message, true); $('locateButton').disabled = false;
    }, { enableHighAccuracy: false, timeout: 10000, maximumAge: 60000 });
  }

  $('locationForm').addEventListener('submit', searchPlace);
  $('locationQuery').addEventListener('input', () => {
    const query = $('locationQuery').value.trim();
    selectedPlace = null;
    window.clearTimeout(suggestionTimer);
    const coordinates = /^-?\d+(?:\.\d+)?\s*[, ]\s*-?\d+(?:\.\d+)?$/.test(query);
    $('findAreaButton').disabled = !coordinates;
    $('locationChoices').replaceChildren();
    if (coordinates || query.length < 2) { $('locationChoices').replaceChildren(); return; }
    const requestId = ++suggestionRequest;
    suggestionTimer = window.setTimeout(async () => {
      try {
        const results = await api(`/api/location/search?q=${encodeURIComponent(query)}`);
        if (requestId === suggestionRequest && $('locationQuery').value.trim() === query) renderChoices(results.results);
      } catch (error) { if (requestId === suggestionRequest) $('locationChoices').replaceChildren(); }
    }, 600);
  });
  $('clearHistory').addEventListener('click', () => clearHistory().catch(error => notify(error.message, true)));
  $('locateButton').addEventListener('click', locateUser);
  $('helpBtn').addEventListener('click', () => window.alert('This educational app uses live weather and elevation with generated class labels and illustrative scores and curves. They do not describe real-world missile performance.'));
  window.addEventListener('resize', () => draw(), { passive: true });
  document.querySelectorAll('.nav-link').forEach(link => link.addEventListener('click', () => {
    document.querySelectorAll('.nav-link').forEach(item => item.classList.remove('active'));
    link.classList.add('active');
  }));

  draw();
  initializeMap(); loadMetrics(); loadHistory();
  api('/api/health').then(health => { if (!health.model_loaded) notify('Model is not set up yet. Follow the README training steps.', true); }).catch(() => notify('Start the Flask server using the README steps.', true));
})();
