(function () {
  "use strict";

  const API = "";
  let map, marker, pathLine, waypointMarkers = [], waypoints = [];
  let currentMode = "teleport";
  let walkSpeed = "walk";
  let joystickSpeed = "walk";
  let ws = null;
  let joystickWs = null;
  let joystickActive = false;

  // --- Map init ---
  function initMap() {
    map = L.map("map").setView([25.033, 121.565], 14);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: "&copy; OSM contributors",
    }).addTo(map);

    marker = L.circleMarker([0, 0], {
      radius: 7, color: "#007aff", fillColor: "#007aff", fillOpacity: 1, weight: 2,
    });

    pathLine = L.polyline([], { color: "#007aff", weight: 3, opacity: 0.7 }).addTo(map);

    map.on("click", onMapClick);
  }

  // --- WebSocket ---
  function connectWs() {
    const proto = location.protocol === "https:" ? "wss:" : "ws:";
    ws = new WebSocket(`${proto}//${location.host}/ws/position`);
    ws.onmessage = (e) => {
      const data = JSON.parse(e.data);
      if (data.type === "position") {
        updateMarker(data.lat, data.lng);
      } else if (data.type === "status") {
        updateChips(data);
      }
    };
    ws.onclose = () => setTimeout(connectWs, 2000);
  }

  function connectJoystickWs() {
    const proto = location.protocol === "https:" ? "wss:" : "ws:";
    joystickWs = new WebSocket(`${proto}//${location.host}/ws/joystick`);
    joystickWs.onclose = () => setTimeout(connectJoystickWs, 2000);
  }

  function updateMarker(lat, lng) {
    if (!marker._map) marker.addTo(map);
    marker.setLatLng([lat, lng]);
  }

  function updateChips(data) {
    const tc = document.getElementById("chip-tunnel");
    const dc = document.getElementById("chip-device");
    if (data.tunnel === "running") { tc.className = "chip green"; }
    else if (data.tunnel === "reconnecting" || data.tunnel === "restarting") { tc.className = "chip amber"; }
    else { tc.className = "chip red"; }
    dc.className = data.device ? "chip green" : "chip red";
  }

  // --- Map click handler ---
  function onMapClick(e) {
    const { lat, lng } = e.latlng;
    if (currentMode === "teleport") {
      doTeleport(lat, lng);
    } else if (currentMode === "walk") {
      addWaypoint(lat, lng);
    }
  }

  // --- Teleport ---
  let lastTeleportPos = null;

  async function doTeleport(lat, lng) {
    if (lastTeleportPos) {
      const d = haversineKm(lastTeleportPos[0], lastTeleportPos[1], lat, lng);
      if (d > 10 && !confirm(`Distance: ${d.toFixed(1)} km — this may be detected as anomalous. Continue?`)) {
        return;
      }
    }
    const res = await fetch(`${API}/api/teleport`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ lat, lng }),
    });
    const data = await res.json();
    lastTeleportPos = [lat, lng];
    document.getElementById("teleport-coords").textContent =
      `${lat.toFixed(6)}, ${lng.toFixed(6)}`;
  }

  function haversineKm(lat1, lng1, lat2, lng2) {
    const R = 6371;
    const dLat = (lat2 - lat1) * Math.PI / 180;
    const dLng = (lng2 - lng1) * Math.PI / 180;
    const a = Math.sin(dLat / 2) ** 2 + Math.cos(lat1 * Math.PI / 180) * Math.cos(lat2 * Math.PI / 180) * Math.sin(dLng / 2) ** 2;
    return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
  }

  // --- Walk ---
  function addWaypoint(lat, lng) {
    waypoints.push([lat, lng]);
    const m = L.circleMarker([lat, lng], {
      radius: 5, color: "#ff9f0a", fillColor: "#ff9f0a", fillOpacity: 1,
    }).addTo(map);
    waypointMarkers.push(m);
    pathLine.setLatLngs(waypoints);
    renderWaypointList();
  }

  function clearWaypoints() {
    waypoints = [];
    waypointMarkers.forEach((m) => map.removeLayer(m));
    waypointMarkers = [];
    pathLine.setLatLngs([]);
    renderWaypointList();
  }

  function renderWaypointList() {
    const ul = document.getElementById("waypoint-list");
    ul.innerHTML = waypoints
      .map((w, i) => `<li>${i + 1}. ${w[0].toFixed(5)}, ${w[1].toFixed(5)}</li>`)
      .join("");
  }

  async function startWalk() {
    if (waypoints.length < 2) return alert("Need at least 2 waypoints");
    const snap = document.getElementById("walk-snap").checked;
    const res = await fetch(`${API}/api/walk/start`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ waypoints, snap, speed: walkSpeed }),
    });
    const data = await res.json();
    document.getElementById("walk-info").textContent =
      `${data.snapped ? "Snapped" : "Polyline"} · ${(data.distance_m / 1000).toFixed(2)} km · ${data.points_count} pts`;
    document.getElementById("btn-walk-start").disabled = true;
    document.getElementById("btn-walk-pause").disabled = false;
    document.getElementById("btn-walk-stop").disabled = false;
  }

  async function pauseWalk() {
    await fetch(`${API}/api/walk/pause`, { method: "POST" });
    document.getElementById("btn-walk-pause").textContent = "Resume";
    document.getElementById("btn-walk-pause").onclick = resumeWalk;
  }

  async function resumeWalk() {
    await fetch(`${API}/api/walk/resume`, { method: "POST" });
    document.getElementById("btn-walk-pause").textContent = "Pause";
    document.getElementById("btn-walk-pause").onclick = pauseWalk;
  }

  async function stopWalk() {
    await fetch(`${API}/api/walk/stop`, { method: "POST" });
    document.getElementById("btn-walk-start").disabled = false;
    document.getElementById("btn-walk-pause").disabled = true;
    document.getElementById("btn-walk-stop").disabled = true;
  }

  // --- Joystick ---
  async function startJoystick() {
    const center = map.getCenter();
    const pos = marker._map ? marker.getLatLng() : center;
    await fetch(`${API}/api/joystick/start`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ lat: pos.lat, lng: pos.lng }),
    });
    joystickActive = true;
    document.getElementById("btn-joy-start").disabled = true;
    document.getElementById("btn-joy-stop").disabled = false;
  }

  async function stopJoystick() {
    await fetch(`${API}/api/joystick/stop`, { method: "POST" });
    joystickActive = false;
    document.getElementById("btn-joy-start").disabled = false;
    document.getElementById("btn-joy-stop").disabled = true;
  }

  function sendJoystickUpdate(heading, moving) {
    if (joystickWs && joystickWs.readyState === WebSocket.OPEN) {
      joystickWs.send(JSON.stringify({ heading, speed_step: joystickSpeed, moving }));
    }
  }

  // --- Joystick drag ---
  function initJoystickDrag() {
    const pad = document.getElementById("joystick");
    const knob = document.getElementById("joystick-knob");
    let dragging = false;

    function onMove(x, y) {
      const rect = pad.getBoundingClientRect();
      const cx = rect.left + rect.width / 2;
      const cy = rect.top + rect.height / 2;
      const dx = x - cx;
      const dy = y - cy;
      const maxR = rect.width / 2 - 18;
      const dist = Math.min(Math.sqrt(dx * dx + dy * dy), maxR);
      const angle = Math.atan2(dx, -dy);
      const heading = ((angle * 180) / Math.PI + 360) % 360;
      const kx = Math.sin(angle) * dist;
      const ky = -Math.cos(angle) * dist;
      knob.style.transform = `translate(calc(-50% + ${kx}px), calc(-50% + ${ky}px))`;
      sendJoystickUpdate(heading, dist > 5);
    }

    function resetKnob() {
      knob.style.transform = "translate(-50%, -50%)";
      sendJoystickUpdate(0, false);
    }

    knob.addEventListener("pointerdown", (e) => {
      dragging = true;
      knob.setPointerCapture(e.pointerId);
    });
    document.addEventListener("pointermove", (e) => { if (dragging) onMove(e.clientX, e.clientY); });
    document.addEventListener("pointerup", () => { if (dragging) { dragging = false; resetKnob(); } });
  }

  // --- Keyboard joystick ---
  const keyState = { up: false, down: false, left: false, right: false };
  function updateKeyboardJoystick() {
    if (!joystickActive) return;
    let heading = null;
    let moving = false;
    if (keyState.up && !keyState.down) { heading = 0; moving = true; }
    if (keyState.down && !keyState.up) { heading = 180; moving = true; }
    if (keyState.right && !keyState.left) { heading = heading === null ? 90 : heading === 0 ? 45 : heading === 180 ? 135 : 90; moving = true; }
    if (keyState.left && !keyState.right) { heading = heading === null ? 270 : heading === 0 ? 315 : heading === 180 ? 225 : 270; moving = true; }
    sendJoystickUpdate(heading ?? 0, moving);
  }

  document.addEventListener("keydown", (e) => {
    if (e.target.tagName === "INPUT") return;
    const k = e.key.toLowerCase();
    if (k === "arrowup" || k === "w") { keyState.up = true; updateKeyboardJoystick(); }
    if (k === "arrowdown" || k === "s") { keyState.down = true; updateKeyboardJoystick(); }
    if (k === "arrowleft" || k === "a") { keyState.left = true; updateKeyboardJoystick(); }
    if (k === "arrowright" || k === "d") { keyState.right = true; updateKeyboardJoystick(); }
    if (k === " " && currentMode === "joystick") {
      e.preventDefault();
      const steps = ["walk", "run", "bike"];
      const idx = (steps.indexOf(joystickSpeed) + 1) % 3;
      joystickSpeed = steps[idx];
      activatePills("joystick-speed-pills", joystickSpeed);
    }
  });

  document.addEventListener("keyup", (e) => {
    const k = e.key.toLowerCase();
    if (k === "arrowup" || k === "w") keyState.up = false;
    if (k === "arrowdown" || k === "s") keyState.down = false;
    if (k === "arrowleft" || k === "a") keyState.left = false;
    if (k === "arrowright" || k === "d") keyState.right = false;
    updateKeyboardJoystick();
  });

  // --- Mode tabs ---
  function switchMode(mode) {
    currentMode = mode;
    document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t.dataset.mode === mode));
    document.querySelectorAll(".panel").forEach((p) => p.classList.add("hidden"));
    document.getElementById("panel-" + mode).classList.remove("hidden");
  }

  function activatePills(containerId, speed) {
    document.querySelectorAll(`#${containerId} .pill`).forEach((p) =>
      p.classList.toggle("active", p.dataset.speed === speed)
    );
  }

  // --- Connect ---
  async function doConnect() {
    const pw = document.getElementById("sudo-pw").value;
    if (!pw) return;
    const res = await fetch(`${API}/api/connect`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ password: pw }),
    });
    if (res.ok) {
      document.getElementById("sudo-pw").value = "";
      document.getElementById("btn-connect").disabled = true;
      document.getElementById("btn-disconnect").disabled = false;
      updateChips({ tunnel: "running", device: true });
    }
  }

  async function doDisconnect() {
    await fetch(`${API}/api/disconnect`, { method: "POST" });
    document.getElementById("btn-connect").disabled = false;
    document.getElementById("btn-disconnect").disabled = true;
    updateChips({ tunnel: "stopped", device: false });
  }

  // --- Favorites ---
  async function loadFavorites() {
    const [locs, routes] = await Promise.all([
      fetch(`${API}/api/favorites/locations`).then((r) => r.json()),
      fetch(`${API}/api/favorites/routes`).then((r) => r.json()),
    ]);
    renderFavLocations(locs);
    renderFavRoutes(routes);
  }

  function renderFavLocations(locs) {
    const ul = document.getElementById("fav-loc-list");
    ul.innerHTML = locs
      .map(
        (l) =>
          `<li data-lat="${l.lat}" data-lng="${l.lng}">` +
          `<span>\u2605 ${l.name}</span>` +
          `<span class="fav-del" data-id="${l.id}" data-type="loc">\u2715</span></li>`
      )
      .join("");
  }

  function renderFavRoutes(routes) {
    const ul = document.getElementById("fav-route-list");
    ul.innerHTML = routes
      .map(
        (r) =>
          `<li data-route='${JSON.stringify(r.waypoints)}' data-mode="${r.mode}">` +
          `<span>\u25CA ${r.name}</span>` +
          `<span class="fav-del" data-id="${r.id}" data-type="route">\u2715</span></li>`
      )
      .join("");
  }

  async function deleteFav(type, id) {
    const endpoint = type === "loc" ? "locations" : "routes";
    await fetch(`${API}/api/favorites/${endpoint}/${id}`, { method: "DELETE" });
    loadFavorites();
  }

  async function saveFavLocation() {
    const name = prompt("Name this location:");
    if (!name) return;
    const pos = marker.getLatLng();
    await fetch(`${API}/api/favorites/locations`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, lat: pos.lat, lng: pos.lng }),
    });
    loadFavorites();
  }

  async function saveFavRoute() {
    if (waypoints.length < 2) return alert("Need at least 2 waypoints");
    const name = prompt("Name this route:");
    if (!name) return;
    const snap = document.getElementById("walk-snap").checked;
    await fetch(`${API}/api/favorites/routes`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, mode: snap ? "snap" : "polyline", waypoints }),
    });
    loadFavorites();
  }

  // --- Event bindings ---
  function bindEvents() {
    document.getElementById("btn-connect").onclick = doConnect;
    document.getElementById("btn-disconnect").onclick = doDisconnect;
    document.getElementById("btn-save-location").onclick = saveFavLocation;
    document.getElementById("btn-save-route").onclick = saveFavRoute;

    document.querySelectorAll(".tab").forEach((t) =>
      t.addEventListener("click", () => switchMode(t.dataset.mode))
    );

    document.querySelectorAll("#speed-pills .pill").forEach((p) =>
      p.addEventListener("click", () => { walkSpeed = p.dataset.speed; activatePills("speed-pills", walkSpeed); })
    );
    document.querySelectorAll("#joystick-speed-pills .pill").forEach((p) =>
      p.addEventListener("click", () => { joystickSpeed = p.dataset.speed; activatePills("joystick-speed-pills", joystickSpeed); })
    );

    document.getElementById("btn-walk-start").onclick = startWalk;
    document.getElementById("btn-walk-pause").onclick = pauseWalk;
    document.getElementById("btn-walk-stop").onclick = stopWalk;
    document.getElementById("btn-clear-waypoints").onclick = clearWaypoints;

    document.getElementById("btn-joy-start").onclick = startJoystick;
    document.getElementById("btn-joy-stop").onclick = stopJoystick;

    document.getElementById("favorites-section").addEventListener("click", (e) => {
      const del = e.target.closest(".fav-del");
      if (del) {
        e.stopPropagation();
        deleteFav(del.dataset.type, del.dataset.id);
        return;
      }
      const li = e.target.closest("li");
      if (!li) return;
      if (li.dataset.lat) {
        doTeleport(parseFloat(li.dataset.lat), parseFloat(li.dataset.lng));
      } else if (li.dataset.route) {
        const wps = JSON.parse(li.dataset.route);
        clearWaypoints();
        wps.forEach((w) => addWaypoint(w[0], w[1]));
        switchMode("walk");
      }
    });

    initJoystickDrag();
  }

  // --- Init ---
  function init() {
    initMap();
    connectWs();
    connectJoystickWs();
    bindEvents();
    loadFavorites();
  }

  document.addEventListener("DOMContentLoaded", init);
})();
