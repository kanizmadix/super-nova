const ws = new WebSocket("ws://" + location.host + "/ws");
let mediaRecorder = null;
let chunks = [];

async function startRec(){
  const s = await navigator.mediaDevices.getUserMedia({audio:true});
  mediaRecorder = new MediaRecorder(s);
  mediaRecorder.ondataavailable = e => chunks.push(e.data);
  mediaRecorder.start();
}
function stopRec(){ mediaRecorder.stop(); }
