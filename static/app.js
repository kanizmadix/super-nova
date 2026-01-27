const ws = new WebSocket("ws://" + location.host + "/ws");
ws.onmessage = e => console.log(e.data);
const mic = document.getElementById("mic");
mic.onclick = () => alert("recording soon");
