/**
 * app.js — Real‑time + historical soil moisture graph.
 *
 * Loads 365‑day history from Flask (/history) and plots it,
 * then listens for live updates via Socket.IO and appends them.
 */

const socket = io();

// Update the numeric display
const el = document.getElementById('moist');

// Chart.js setup
const canvas = document.getElementById('moistChart');
const ctx = canvas.getContext('2d');

const data = {
  labels: [],
  datasets: [{
    label: 'Soil Moisture (%)',
    data: [],
    borderColor: 'green',
    backgroundColor: 'rgba(0, 128, 0, 0.2)',
    tension: 0.2,
    pointRadius: 0
  }]
};

const config = {
  type: 'line',
  data: data,
  options: {
    animation: false,
    responsive: true,
    scales: {
      x: {
        ticks: {
          maxRotation: 0,
          autoSkip: true,
          maxTicksLimit: 10
        }
      },
      y: {
        min: 0,
        max: 100
      }
    }
  }
};

const chart = new Chart(ctx, config);

// ------------------------------------------------------------
// Load 365‑day history from Flask
// ------------------------------------------------------------
async function loadHistory() {
  try {
    const res = await fetch('/history?days=365');
    const history = await res.json();

    history.forEach(point => {
      const ts = new Date(point.ts * 1000);
      const label = ts.toLocaleDateString() + " " + ts.toLocaleTimeString();

      data.labels.push(label);
      data.datasets[0].data.push(point.value);
    });

    chart.update();
    console.log(`Loaded ${history.length} historical points`);
  } catch (err) {
    console.error("Failed to load history:", err);
  }
}

// Load history before live updates start
loadHistory();

// ------------------------------------------------------------
// Live updates via Socket.IO
// ------------------------------------------------------------
socket.on('soil:reading', payload => {
  const value = Number(payload.value);
  const ts = new Date(payload.ts * 1000);

  // Update text
  el.textContent = value.toFixed(1);

  // Add to chart
  const label = ts.toLocaleTimeString();
  data.labels.push(label);
  data.datasets[0].data.push(value);

  // Keep last N live points (optional)
  const MAX_POINTS = 200;
  if (data.labels.length > MAX_POINTS) {
    data.labels.shift();
    data.datasets[0].data.shift();
  }

  chart.update();
});
