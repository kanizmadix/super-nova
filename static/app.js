/* Nova dashboard frontend — vanilla JS, no frameworks. */
(() => {
  "use strict";

  // ---------- DOM ----------
  const $ = (sel) => document.querySelector(sel);
  const chatEl = $("#chat");
  const micBtn = $("#mic-btn");
  const viz = $("#viz");
  const vizCtx = viz.getContext("2d");
  const textForm = $("#text-form");
  const textBox = $("#text-box");
  const historyList = $("#history-list");
  const factsList = $("#facts-list");
  const remindersList = $("#reminders-list");
  const statusDot = $("#status-dot");
  const statusText = $("#status-text");
  const modeTag = $("#mode-tag");
  const clearChatBtn = $("#clear-chat");
  const tabs = document.querySelectorAll(".tab");
  const langChips = $("#lang-chips");
  const activeLangTag = $("#active-lang-tag");
  const flagIndicator = $("#flag-indicator");
  const multiToggle = $("#multi-toggle");
  const tpSrc = $("#tp-src");
  const tpTgt = $("#tp-tgt");
  const tpInput = $("#tp-input");
  const tpResult = $("#tp-result");
  const tpTranslateBtn = $("#tp-translate");
  const tpDetectBtn = $("#tp-detect");
  const tpTranslitBtn = $("#tp-translit");
  const tpSwapBtn = $("#tp-swap");
  const tpCopyBtn = $("#tp-copy");
  const tpSpeakBtn = $("#tp-speak");

  // ---------- state ----------
  let mediaRecorder = null;
  let mediaStream = null;
  let audioCtx = null;
  let analyser = null;
  let recordedChunks = [];
  let isRecording = false;
  let serverAlive = false;
  let speakResponses = true;
  let spaceHeld = false;
  let vizRAF = null;
  let webSpeechRecognition = null;

  // Multilingual state
  let activeLanguage = "en";
  let multilingualMode = false;
  let LANGS = []; // [{code, name, native, script, it2}]

  // BCP-47 mapping for browser SpeechSynthesis
  const BCP47 = {
    en: "en-US", hi: "hi-IN", bn: "bn-IN", ta: "ta-IN", te: "te-IN",
    kn: "kn-IN", ml: "ml-IN", mr: "mr-IN", gu: "gu-IN", pa: "pa-IN",
    or: "or-IN", as: "as-IN", ur: "ur-IN", ne: "ne-NP", sd: "sd-IN",
    ks: "ks-IN", sa: "sa-IN", mai: "mai-IN", kok: "kok-IN", doi: "doi-IN",
    brx: "brx-IN", mni: "mni-IN", sat: "sat-IN",
  };

  // ---------- utils ----------
  const escapeHTML = (s) =>
    String(s ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");

  function setStatus(state, text) {
    statusDot.classList.remove("online", "offline", "busy");
    statusDot.classList.add(state);
    statusText.textContent = text;
  }

  function setMode(serverMode) {
    if (serverMode) {
      modeTag.textContent = "server mode";
      modeTag.classList.remove("fallback");
    } else {
      modeTag.textContent = "browser-only mode";
      modeTag.classList.add("fallback");
    }
  }

  function addBubble(kind, text) {
    const div = document.createElement("div");
    div.className = `bubble ${kind}`;
    div.textContent = text;
    chatEl.appendChild(div);
    chatEl.scrollTop = chatEl.scrollHeight;
    return div;
  }

  function speakBrowser(text, lang) {
    if (!text) return;
    if (!("speechSynthesis" in window)) return;
    try {
      window.speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(text);
      u.rate = 1.05;
      u.pitch = 1.0;
      u.volume = 1.0;
      u.lang = BCP47[lang || activeLanguage] || "en-US";
      window.speechSynthesis.speak(u);
    } catch (e) {
      console.warn("speech synthesis failed", e);
    }
  }

  function speakText(text) {
    if (!speakResponses || !text) return;
    speakBrowser(text, activeLanguage);
  }

  // ---------- languages ----------
  async function loadLanguages() {
    try {
      const res = await fetch("/languages");
      LANGS = await res.json();
      if (!Array.isArray(LANGS) || !LANGS.length) {
        LANGS = [{ code: "en", name: "English", native: "English", script: "Latin" }];
      }
    } catch (e) {
      console.warn("loadLanguages failed", e);
      LANGS = [{ code: "en", name: "English", native: "English", script: "Latin" }];
    }
    renderLanguagePicker(LANGS);
    populateTranslateDropdowns(LANGS);
    setLanguage("en");
  }

  function renderLanguagePicker(langs) {
    langChips.innerHTML = "";
    langs.forEach((lng) => {
      const chip = document.createElement("button");
      chip.className = "lang-chip";
      chip.dataset.code = lng.code;
      chip.title = `${lng.name} · ${lng.script}`;
      chip.innerHTML = `
        <span class="native">${escapeHTML(lng.native)}</span>
        <span class="english">${escapeHTML(lng.name)}</span>
      `;
      chip.addEventListener("click", () => setLanguage(lng.code));
      langChips.appendChild(chip);
    });
  }

  function populateTranslateDropdowns(langs) {
    [tpSrc, tpTgt].forEach((sel) => {
      if (!sel) return;
      sel.innerHTML = "";
      langs.forEach((lng) => {
        const opt = document.createElement("option");
        opt.value = lng.code;
        opt.textContent = `${lng.name} (${lng.native})`;
        sel.appendChild(opt);
      });
    });
    if (tpSrc) tpSrc.value = "en";
    if (tpTgt) tpTgt.value = "hi";
  }

  function setLanguage(code) {
    const lng = LANGS.find((l) => l.code === code) || LANGS[0];
    if (!lng) return;
    activeLanguage = lng.code;
    document.querySelectorAll(".lang-chip").forEach((c) => {
      c.classList.toggle("active", c.dataset.code === lng.code);
    });
    if (activeLangTag) activeLangTag.textContent = `${lng.code.toUpperCase()} · ${lng.name}`;
    if (flagIndicator) flagIndicator.textContent = lng.code.toUpperCase();
  }

  // ---------- translation API ----------
  async function translate(text, src, tgt) {
    const res = await fetch("/translate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, src, tgt }),
    });
    return res.json();
  }

  async function transliterate(text, target, direction = "to_indic") {
    const res = await fetch("/transliterate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, target, direction }),
    });
    return res.json();
  }

  async function detectLanguageRemote(text) {
    const res = await fetch("/detect", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    });
    return res.json();
  }

  function showTpResult(text, isError = false) {
    tpResult.textContent = text || "—";
    tpResult.classList.toggle("error", !!isError);
  }

  // ---------- server health ----------
  async function checkHealth() {
    try {
      const r = await fetch("/health", { cache: "no-store" });
      if (!r.ok) throw new Error("non-200");
      serverAlive = true;
      setStatus("online", "online");
      setMode(true);
    } catch {
      serverAlive = false;
      setStatus("offline", "offline · browser fallback");
      setMode(false);
    }
  }

  // ---------- send text command ----------
  async function sendCommand(text) {
    text = (text || "").trim();
    if (!text) return;
    addBubble("user", text);
    setStatus("busy", "thinking…");

    let response = "";
    if (serverAlive) {
      try {
        const r = await fetch("/command", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text, speak: false, language: activeLanguage }),
        });
        const data = await r.json();
        response = data.response || "(no response)";
      } catch (e) {
        response = "(server unreachable) " + e.message;
      }
    } else {
      response = `(offline) Echo: ${text}`;
    }

    // If multilingual mode is on and the active language isn't English,
    // try to translate the response from English -> active language for display/speak.
    if (multilingualMode && activeLanguage !== "en" && serverAlive && response) {
      try {
        const tr = await translate(response, "en", activeLanguage);
        if (tr && tr.text && !tr.error) {
          response = tr.text;
        }
      } catch (e) { /* keep original */ }
    }

    addBubble("nova", response);
    speakText(response);
    setStatus(serverAlive ? "online" : "offline", serverAlive ? "online" : "offline");
    refreshSidePanels();
  }

  // ---------- transcribe blob ----------
  async function transcribeBlob(blob) {
    if (!serverAlive) return null;
    const fd = new FormData();
    const ext = (blob.type.split("/")[1] || "webm").split(";")[0];
    fd.append("file", blob, `utt.${ext}`);
    try {
      const r = await fetch("/transcribe", { method: "POST", body: fd });
      const data = await r.json();
      return data.text || "";
    } catch (e) {
      console.warn("transcribe failed", e);
      return null;
    }
  }

  // ---------- recording ----------
  async function ensureMicAccess() {
    if (mediaStream) return mediaStream;
    try {
      mediaStream = await navigator.mediaDevices.getUserMedia({
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          channelCount: 1,
        },
      });
      audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      const src = audioCtx.createMediaStreamSource(mediaStream);
      analyser = audioCtx.createAnalyser();
      analyser.fftSize = 1024;
      src.connect(analyser);
      return mediaStream;
    } catch (e) {
      addBubble("system", "mic permission denied");
      throw e;
    }
  }

  function pickMimeType() {
    const candidates = [
      "audio/webm;codecs=opus",
      "audio/webm",
      "audio/ogg;codecs=opus",
      "audio/mp4",
      "",
    ];
    for (const m of candidates) {
      if (!m) return "";
      if (window.MediaRecorder && MediaRecorder.isTypeSupported(m)) return m;
    }
    return "";
  }

  async function startRecording() {
    if (isRecording) return;
    try {
      await ensureMicAccess();
    } catch {
      startBrowserSTT();
      return;
    }

    const mimeType = pickMimeType();
    try {
      mediaRecorder = mimeType
        ? new MediaRecorder(mediaStream, { mimeType })
        : new MediaRecorder(mediaStream);
    } catch (e) {
      console.warn("MediaRecorder failed", e);
      startBrowserSTT();
      return;
    }
    recordedChunks = [];
    mediaRecorder.ondataavailable = (e) => {
      if (e.data && e.data.size > 0) recordedChunks.push(e.data);
    };
    mediaRecorder.onstop = handleRecorderStop;
    mediaRecorder.start();
    isRecording = true;
    micBtn.classList.add("recording");
    setStatus("busy", "listening…");
    drawViz();
  }

  function stopRecording() {
    if (!isRecording) return;
    isRecording = false;
    micBtn.classList.remove("recording");
    if (mediaRecorder && mediaRecorder.state !== "inactive") {
      try { mediaRecorder.stop(); } catch {}
    }
    if (vizRAF) { cancelAnimationFrame(vizRAF); vizRAF = null; }
    clearViz();
  }

  async function handleRecorderStop() {
    if (!recordedChunks.length) {
      setStatus(serverAlive ? "online" : "offline", serverAlive ? "online" : "offline");
      return;
    }
    const blob = new Blob(recordedChunks, { type: mediaRecorder.mimeType || "audio/webm" });
    setStatus("busy", "transcribing…");

    if (serverAlive) {
      const text = await transcribeBlob(blob);
      if (text === null) {
        addBubble("system", "transcription failed");
        setStatus("online", "online");
        return;
      }
      if (!text.trim()) {
        addBubble("system", "no speech detected");
        setStatus("online", "online");
        return;
      }
      await sendCommand(text);
    } else {
      addBubble("system", "server offline — using browser speech recognition");
      startBrowserSTT();
    }
  }

  // ---------- browser fallback STT ----------
  function startBrowserSTT() {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) {
      addBubble("system", "browser speech recognition not supported");
      return;
    }
    if (webSpeechRecognition) {
      try { webSpeechRecognition.stop(); } catch {}
    }
    webSpeechRecognition = new SR();
    webSpeechRecognition.lang = BCP47[activeLanguage] || "en-US";
    webSpeechRecognition.interimResults = false;
    webSpeechRecognition.maxAlternatives = 1;

    setStatus("busy", "listening (browser)…");
    micBtn.classList.add("recording");

    webSpeechRecognition.onresult = (ev) => {
      const text = ev.results?.[0]?.[0]?.transcript || "";
      if (text.trim()) sendCommand(text);
    };
    webSpeechRecognition.onerror = (ev) => {
      addBubble("system", "STT error: " + ev.error);
    };
    webSpeechRecognition.onend = () => {
      micBtn.classList.remove("recording");
      setStatus(serverAlive ? "online" : "offline", serverAlive ? "online" : "offline");
    };
    try { webSpeechRecognition.start(); } catch (e) {
      addBubble("system", "could not start STT: " + e.message);
    }
  }

  // ---------- waveform viz ----------
  function drawViz() {
    if (!analyser) return;
    const buf = new Uint8Array(analyser.fftSize);
    const w = viz.width, h = viz.height;

    const tick = () => {
      analyser.getByteTimeDomainData(buf);
      vizCtx.clearRect(0, 0, w, h);

      const grad = vizCtx.createLinearGradient(0, 0, w, 0);
      grad.addColorStop(0, "#6366f1");
      grad.addColorStop(0.5, "#8b5cf6");
      grad.addColorStop(1, "#ec4899");

      vizCtx.lineWidth = 2;
      vizCtx.strokeStyle = grad;
      vizCtx.beginPath();
      const slice = w / buf.length;
      let x = 0;
      for (let i = 0; i < buf.length; i++) {
        const v = buf[i] / 128.0;
        const y = (v * h) / 2;
        if (i === 0) vizCtx.moveTo(x, y);
        else vizCtx.lineTo(x, y);
        x += slice;
      }
      vizCtx.lineTo(w, h / 2);
      vizCtx.stroke();

      vizRAF = requestAnimationFrame(tick);
    };
    tick();
  }

  function clearViz() { vizCtx.clearRect(0, 0, viz.width, viz.height); }

  // ---------- side panels ----------
  async function refreshSidePanels() {
    if (!serverAlive) return;
    try {
      const [hRes, fRes, rRes] = await Promise.all([
        fetch("/history?limit=50"),
        fetch("/facts"),
        fetch("/reminders"),
      ]);
      const h = await hRes.json();
      const f = await fRes.json();
      const r = await rRes.json();
      renderHistory(h.history || []);
      renderFacts(f.facts || {});
      renderReminders(r.reminders || []);
    } catch (e) {
      console.warn("refresh failed", e);
    }
  }

  function renderHistory(items) {
    if (!items.length) {
      historyList.innerHTML = `<div class="empty">No commands yet.</div>`;
      return;
    }
    const html = items
      .slice()
      .reverse()
      .map((it) => {
        const ts = it.timestamp ? new Date(it.timestamp).toLocaleTimeString() : "";
        return `
          <div class="history-item">
            <span class="cmd">${escapeHTML(it.command)}</span>
            <span class="resp">${escapeHTML(it.response)}</span>
            <span class="ts">${escapeHTML(ts)}</span>
          </div>`;
      })
      .join("");
    historyList.innerHTML = html;
  }

  function renderFacts(facts) {
    const keys = Object.keys(facts || {});
    if (!keys.length) {
      factsList.innerHTML = `<div class="empty">No stored facts.</div>`;
      return;
    }
    factsList.innerHTML = keys
      .map(
        (k) =>
          `<div class="chip"><span class="k">${escapeHTML(k)}</span><span class="v">${escapeHTML(
            facts[k]
          )}</span></div>`
      )
      .join("");
  }

  function renderReminders(items) {
    if (!items.length) {
      remindersList.innerHTML = `<div class="empty">No reminders.</div>`;
      return;
    }
    remindersList.innerHTML = items
      .map(
        (r) => `
        <div class="reminder-item">
          <div class="when">${escapeHTML(r.when || "—")}</div>
          <div class="text">${escapeHTML(r.text || "")}</div>
        </div>`
      )
      .join("");
  }

  // ---------- events ----------
  micBtn.addEventListener("click", () => {
    if (isRecording) stopRecording();
    else startRecording();
  });

  textForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const t = textBox.value;
    textBox.value = "";
    sendCommand(t);
  });

  clearChatBtn.addEventListener("click", () => {
    chatEl.innerHTML = "";
    addBubble("system", "conversation cleared");
  });

  tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      tabs.forEach((t) => t.classList.remove("active"));
      tab.classList.add("active");
      const name = tab.dataset.tab;
      document.querySelectorAll(".tab-pane").forEach((p) => p.classList.remove("active"));
      const pane = document.getElementById(`tab-${name}`);
      if (pane) pane.classList.add("active");
    });
  });

  // Multilingual toggle
  if (multiToggle) {
    multiToggle.addEventListener("change", (e) => {
      multilingualMode = !!e.target.checked;
      addBubble("system", `multilingual mode ${multilingualMode ? "on" : "off"}`);
    });
  }

  // Translation panel buttons
  if (tpTranslateBtn) {
    tpTranslateBtn.addEventListener("click", async () => {
      const text = tpInput.value.trim();
      if (!text) { showTpResult("Enter some text first.", true); return; }
      showTpResult("translating…");
      try {
        const data = await translate(text, tpSrc.value, tpTgt.value);
        if (data.error) showTpResult(`${data.error}${data.hint ? " — " + data.hint : ""}`, true);
        else showTpResult(data.text || "(no result)");
      } catch (e) {
        showTpResult("Network error: " + e.message, true);
      }
    });
  }

  if (tpDetectBtn) {
    tpDetectBtn.addEventListener("click", async () => {
      const text = tpInput.value.trim();
      if (!text) { showTpResult("Enter some text first.", true); return; }
      try {
        const data = await detectLanguageRemote(text);
        if (data.error) showTpResult(data.error, true);
        else showTpResult(`Detected language: ${data.language}`);
      } catch (e) {
        showTpResult("Network error: " + e.message, true);
      }
    });
  }

  if (tpTranslitBtn) {
    tpTranslitBtn.addEventListener("click", async () => {
      const text = tpInput.value.trim();
      if (!text) { showTpResult("Enter some text first.", true); return; }
      try {
        const data = await transliterate(text, tpTgt.value, "to_indic");
        if (data.error) showTpResult(data.error, true);
        else showTpResult(data.result || "(no result)");
      } catch (e) {
        showTpResult("Network error: " + e.message, true);
      }
    });
  }

  if (tpSwapBtn) {
    tpSwapBtn.addEventListener("click", () => {
      const tmp = tpSrc.value;
      tpSrc.value = tpTgt.value;
      tpTgt.value = tmp;
    });
  }

  if (tpCopyBtn) {
    tpCopyBtn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(tpResult.textContent || "");
        tpCopyBtn.textContent = "copied!";
        setTimeout(() => (tpCopyBtn.textContent = "copy"), 1200);
      } catch (e) {
        console.warn("clipboard failed", e);
      }
    });
  }

  if (tpSpeakBtn) {
    tpSpeakBtn.addEventListener("click", () => {
      const txt = tpResult.textContent || "";
      if (txt && txt !== "—") speakBrowser(txt, tpTgt.value);
    });
  }

  // AI4Bharat banner quick-links — switch to translate tab and prefill action.
  document.querySelectorAll(".ai4b-link").forEach((btn) => {
    btn.addEventListener("click", () => {
      // Activate translate tab
      tabs.forEach((t) => t.classList.toggle("active", t.dataset.tab === "translate"));
      document.querySelectorAll(".tab-pane").forEach((p) => p.classList.remove("active"));
      $("#tab-translate")?.classList.add("active");
      const a = btn.dataset.action;
      if (a === "translate" && tpTranslateBtn) { /* user clicks Translate */ }
      else if (a === "detect" && tpDetectBtn) { /* manual */ }
      else if (a === "transliterate" && tpTranslitBtn) { /* manual */ }
      tpInput?.focus();
    });
  });

  // Push-to-talk via spacebar
  document.addEventListener("keydown", (e) => {
    if (e.code === "Escape") {
      if (isRecording) stopRecording();
      try { window.speechSynthesis?.cancel(); } catch {}
      return;
    }
    if (e.code !== "Space") return;
    if (document.activeElement === textBox) return;
    if (document.activeElement === tpInput) return;
    if (e.repeat || spaceHeld) return;
    e.preventDefault();
    spaceHeld = true;
    startRecording();
  });
  document.addEventListener("keyup", (e) => {
    if (e.code !== "Space") return;
    if (!spaceHeld) return;
    spaceHeld = false;
    e.preventDefault();
    if (isRecording) stopRecording();
  });

  // ---------- bootstrap ----------
  async function init() {
    addBubble("system", "Nova multilingual dashboard ready");
    await checkHealth();
    await loadLanguages();
    refreshSidePanels();
    setInterval(checkHealth, 5000);
    setInterval(refreshSidePanels, 3000);
  }

  init();
})();

# tweak
