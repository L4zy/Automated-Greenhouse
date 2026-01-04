/**
 * app.js — Real‑time soil moisture display and chart renderer.
 *
 * This script connects to the Flask‑Socket.IO backend and listens for
 * `soil:reading` events published by the BeagleBone’s monitoring service.
 * Each event contains a moisture value and timestamp, which are used to:
 *
 *   • Update the live numeric moisture reading on the page.
 *   • Append a new data point to a scrolling Chart.js line graph.
 *   • Maintain a fixed‑length history buffer for efficient rendering.
 *
 * The chart uses a lightweight category‑based x‑axis (human‑readable
 * timestamps) to avoid requiring time‑adapter libraries, making it ideal
 * for embedded systems. The script runs entirely in the browser and
 * provides a smooth, real‑time visualisation of soil moisture levels.
 */

const socket = io();

// Update the numeric display
const el = document.getElementById('moist');

// Chart.js setup
const canvas = document.getElementById('moistChart');
const ctx = canvas.getContext('2d');

const data = {
  labels: [],      // human-readable timestamps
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
        // default 'category' scale – no adapter needed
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

// Handle incoming readings
socket.on('soil:reading', payload => {
  // payload should contain: value, ts
  const value = Number(payload.value);
  const ts = new Date(payload.ts * 1000);

  // Update text
  el.textContent = value.toFixed(1);

  // Format timestamp for label
  const label = ts.toLocaleTimeString();

  // Push to chart
  data.labels.push(label);
  data.datasets[0].data.push(value);

  // Keep last N points (optional)
  const MAX_POINTS = 200;
  if (data.labels.length > MAX_POINTS) {
    data.labels.shift();
    data.datasets[0].data.shift();
  }

  chart.update();
});
