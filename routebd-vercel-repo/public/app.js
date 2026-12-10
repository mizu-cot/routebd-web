let map, routeLayer;

async function initApp() {
  const res = await fetch("/api/bootstrap");
  const data = await res.json();

  const citySelect = document.getElementById("citySelect");
  citySelect.innerHTML = data.cities.map(c => `<option value="${c}">${c}</option>`).join("");

  const stopsList = document.getElementById("stopsList");
  stopsList.innerHTML = Object.keys(data.stops).sort().map(s => `<option value="${s}">`).join("");

  const emergencyList = document.getElementById("emergencyList");
  emergencyList.innerHTML = data.emergency.map(item => `
    <div class="emergency-item">
      <div>
        <small style="color:#1565c0; font-weight:700;">${item.category}</small><br/>
        <strong>${item.name}</strong>
      </div>
      <a class="call-link" href="tel:${item.phone}">Call ${item.phone}</a>
    </div>
  `).join("");
}

function toggleSection(id) {
  document.getElementById(id).classList.toggle("hidden");
}

function renderMap(geometry, markers) {
  const mapCard = document.getElementById("mapCard");
  mapCard.classList.remove("hidden");

  if (!map) {
    map = L.map("map").setView([23.8069, 90.3687], 13);
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors"
    }).addTo(map);
  }
  if (routeLayer) map.removeLayer(routeLayer);

  routeLayer = L.layerGroup().addTo(map);
  if (geometry && geometry.length > 1) {
    const poly = L.polyline(geometry, { color: "#ef6c00", weight: 5 }).addTo(routeLayer);
    map.fitBounds(poly.getBounds(), { padding: [30, 30] });
  }
  (markers || []).forEach(m => {
    L.marker(m.coords).bindPopup(`<b>${m.name}</b>`).addTo(routeLayer);
  });
  setTimeout(() => map.invalidateSize(), 150);
}

async function findRoutes() {
  const city = document.getElementById("citySelect").value;
  const gender = document.getElementById("genderSelect").value;
  const start = document.getElementById("startInput").value.trim();
  const end = document.getElementById("endInput").value.trim();

  if (!start || !end) return alert("Please select both start position and destination.");

  const res = await fetch(`/api/search?city=${encodeURIComponent(city)}&start=${encodeURIComponent(start)}&end=${encodeURIComponent(end)}&gender=${encodeURIComponent(gender)}`);
  const data = await res.json();
  const container = document.getElementById("resultsContainer");

  if (!res.ok || !data.matches.length) {
    container.innerHTML = `<div class="card">No direct route found between <b>${start}</b> and <b>${end}</b>. Click <b>+ Add New Route / City</b> above to add it!</div>`;
    return;
  }

  window._latestMatches = data.matches;
  container.innerHTML = data.matches.map((m, idx) => {
    const badgeClass = m.mode === "Metrorail" ? "metro" : (m.mode.includes("Leguna") ? "leguna" : "");
    return `
      <div class="route-card">
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
          <div>
            <span class="badge ${badgeClass}">${m.mode}</span>
            <strong style="font-size:1.05rem; margin-left:6px;">${m.name}</strong>
          </div>
          <span style="font-weight:700; color:#1b7a3d; font-size:1.05rem;">Est. Fare: ${m.fare_text} (${m.stops_count} stops)</span>
        </div>
        <p style="margin:8px 0; font-size:0.9rem; color:#475569;">
          <strong>Route:</strong> ${m.segment_stops.join(" → ")}
        </p>
        <ul style="margin:6px 0 10px 18px; padding:0; font-size:0.9rem;">
          ${m.bullets.map(b => `<li>${b}</li>`).join("")}
        </ul>
        <button class="btn-blue" onclick="showRouteOnMap(${idx})">View Mini Route Map</button>
      </div>
    `;
  }).join("");

  showRouteOnMap(0);
}

function showRouteOnMap(index) {
  const item = window._latestMatches[index];
  if (item) renderMap(item.geometry, item.stop_markers);
}

async function submitNewRoute() {
  const payload = {
    city: document.getElementById("newCity").value.trim() || "Dhaka",
    mode: document.getElementById("newMode").value,
    name: document.getElementById("newName").value.trim(),
    fare_min: parseInt(document.getElementById("newFareMin").value, 10),
    fare_max: parseInt(document.getElementById("newFareMax").value, 10) || null,
    notes: document.getElementById("newNotes").value.trim(),
    stops: document.getElementById("newStops").value.split(",")
  };

  if (!payload.name || isNaN(payload.fare_min) || payload.stops.length < 2) {
    return alert("Please enter route name, minimum fare, and at least 2 comma-separated stops.");
  }

  const res = await fetch("/api/routes", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });

  if (res.ok) {
    alert("Route added and mini-map generated!");
    toggleSection("add-route-panel");
    initApp();
  }
}

initApp();
