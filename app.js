const socket = io();
const el = document.getElementById('moist');
socket.on('soil:reading', data => {
  el.textContent = Number(data.value).toFixed(1);
});
