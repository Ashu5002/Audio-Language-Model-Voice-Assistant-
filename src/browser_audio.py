import streamlit as st


_BROWSER_AUDIO_HTML = """
<div id="browser-audio-root"></div>
"""


_BROWSER_AUDIO_CSS = """
:host {
  display: block;
  width: 100%;
}

#browser-audio-root {
  width: 100%;
}

.audio-card {
  background: #111113;
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 14px;
  padding: 14px 12px;
  color: #e5e7eb;
  font-family: Inter, sans-serif;
  box-shadow: 0 10px 24px rgba(0, 0, 0, 0.22);
}

.audio-title {
  color: #f9fafb;
  font-size: 14px;
  font-weight: 700;
  margin-bottom: 4px;
}

.audio-copy {
  color: #9ca3af;
  font-size: 11px;
  line-height: 1.5;
}

.audio-button {
  width: 100%;
  margin-top: 12px;
  border: 1px solid rgba(255, 255, 255, 0.14);
  border-radius: 11px;
  background: linear-gradient(135deg, #ffffff 0%, #eef2ff 100%);
  color: #111827;
  font-size: 12px;
  font-weight: 700;
  padding: 11px 12px;
  cursor: pointer;
}

.audio-button:disabled {
  opacity: 0.7;
  cursor: wait;
}

.audio-stop {
  width: 100%;
  margin-top: 8px;
  border: 1px solid rgba(239, 68, 68, 0.2);
  border-radius: 11px;
  background: rgba(239, 68, 68, 0.1);
  color: #fecaca;
  font-size: 11px;
  font-weight: 700;
  padding: 10px 12px;
  cursor: pointer;
}

.audio-status {
  margin-top: 10px;
  padding: 9px 10px;
  border-radius: 10px;
  font-size: 10.5px;
  line-height: 1.45;
}

.audio-status.info {
  background: rgba(96, 165, 250, 0.08);
  border: 1px solid rgba(96, 165, 250, 0.18);
  color: #bfdbfe;
}

.audio-status.ok {
  background: rgba(16, 185, 129, 0.08);
  border: 1px solid rgba(16, 185, 129, 0.18);
  color: #a7f3d0;
}

.audio-status.error {
  background: rgba(239, 68, 68, 0.08);
  border: 1px solid rgba(239, 68, 68, 0.18);
  color: #fecaca;
}
"""


_BROWSER_AUDIO_JS = """
let recorderState = null;

function setStatus(root, text, cls) {
  const status = root.querySelector("[data-audio-status]");
  if (status) {
    status.className = `audio-status ${cls || "info"}`;
    status.textContent = text;
    status.style.display = "block";
  }
}

function setBusy(root, busy) {
  const startBtn = root.querySelector("[data-audio-start]");
  const stopBtn = root.querySelector("[data-audio-stop]");
  if (startBtn) {
    startBtn.disabled = busy;
    startBtn.textContent = busy ? "Listening..." : "Start browser mic";
  }
  if (stopBtn) {
    stopBtn.disabled = !busy;
  }
}

function rmsFromAnalyser(analyser, buffer) {
  analyser.getByteTimeDomainData(buffer);
  let sum = 0;
  for (let i = 0; i < buffer.length; i += 1) {
    const v = (buffer[i] - 128) / 128;
    sum += v * v;
  }
  return Math.sqrt(sum / buffer.length);
}

function cleanup() {
  if (!recorderState) return;
  try {
    if (recorderState.recorder && recorderState.recorder.state === "recording") {
      recorderState.recorder.stop();
    }
  } catch (_) {}
  try {
    if (recorderState.stream) {
      recorderState.stream.getTracks().forEach((track) => track.stop());
    }
  } catch (_) {}
  try {
    if (recorderState.audioContext) {
      recorderState.audioContext.close();
    }
  } catch (_) {}
  recorderState = null;
}

async function stopRecording(reason) {
  if (!recorderState) return;
  setStatus(recorderState.root, reason || "Stopping...", "info");
  try {
    if (recorderState.recorder && recorderState.recorder.state === "recording") {
      recorderState.recorder.stop();
    }
  } catch (err) {
    console.warn(err);
  }
}

async function startRecording(component) {
  const { root, setStateValue, config } = component;
  cleanup();

  const silenceMs = Number(config?.silence_ms ?? 750);
  const minSpeechMs = Number(config?.min_speech_ms ?? 350);
  const threshold = Number(config?.threshold ?? 0.015);
  const maxMs = Number(config?.max_ms ?? 30000);

  try {
    setBusy(root, true);
    setStatus(root, "Requesting microphone permission...", "info");
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const mimeType = MediaRecorder.isTypeSupported("audio/webm;codecs=opus")
      ? "audio/webm;codecs=opus"
      : "audio/webm";
    const recorder = new MediaRecorder(stream, { mimeType });
    const chunks = [];
    const audioContext = new (window.AudioContext || window.webkitAudioContext)();
    const analyser = audioContext.createAnalyser();
    analyser.fftSize = 2048;
    const source = audioContext.createMediaStreamSource(stream);
    source.connect(analyser);
    const buffer = new Uint8Array(analyser.fftSize);
    const startedAt = Date.now();
    let speechStartedAt = 0;
    let silentSince = 0;
    let rafId = 0;

    recorder.ondataavailable = (event) => {
      if (event.data && event.data.size > 0) {
        chunks.push(event.data);
      }
    };

    recorder.onstop = () => {
      try {
        cancelAnimationFrame(rafId);
      } catch (_) {}
      try {
        source.disconnect();
      } catch (_) {}
      try {
        if (stream) {
          stream.getTracks().forEach((track) => track.stop());
        }
      } catch (_) {}
      try {
        audioContext.close();
      } catch (_) {}

      const blob = new Blob(chunks, { type: mimeType });
      const reader = new FileReader();
      reader.onloadend = () => {
        const result = String(reader.result || "");
        const audioBase64 = result.includes(",") ? result.split(",")[1] : "";
        setBusy(root, false);
        setStatus(root, "Audio captured. Sending to the app...", "ok");
        setStateValue("audio_event", {
          action: "recorded",
          event_id: String(Date.now()),
          mime_type: blob.type || mimeType,
          audio_base64: audioBase64,
        });
        cleanup();
      };
      reader.onerror = () => {
        setBusy(root, false);
        setStatus(root, "Could not read recorded audio.", "error");
        setStateValue("audio_event", {
          action: "error",
          event_id: String(Date.now()),
          error: "Could not read recorded audio.",
        });
        cleanup();
      };
      reader.readAsDataURL(blob);
    };

    recorder.start(250);
    recorderState = { root, setStateValue, config, recorder, stream, audioContext };
    setStatus(root, "Speak now. It will stop after silence.", "ok");

    const tick = () => {
      if (!recorderState || recorder.state !== "recording") return;
      const elapsed = Date.now() - startedAt;
      const rms = rmsFromAnalyser(analyser, buffer);

      if (elapsed > maxMs) {
        stopRecording("Maximum recording time reached.");
        return;
      }

      if (rms >= threshold) {
        if (!speechStartedAt) {
          speechStartedAt = Date.now();
        }
        silentSince = 0;
        setStatus(root, "Listening... keep talking.", "ok");
      } else if (speechStartedAt && Date.now() - speechStartedAt >= minSpeechMs) {
        if (!silentSince) {
          silentSince = Date.now();
        } else if (Date.now() - silentSince >= silenceMs) {
          stopRecording("Silence detected. Finalizing recording...");
          return;
        }
      }

      rafId = requestAnimationFrame(tick);
    };
    rafId = requestAnimationFrame(tick);
  } catch (error) {
    setBusy(root, false);
    setStatus(root, error?.message || "Microphone access failed.", "error");
    setStateValue("audio_event", {
      action: "error",
      event_id: String(Date.now()),
      error: error?.message || "Microphone access failed.",
    });
    cleanup();
  }
}

export default function(component) {
  const { parentElement, data, setStateValue } = component;
  const root = parentElement.querySelector("#browser-audio-root");
  const config = data?.config ?? {};
  const enabled = Boolean(data?.enabled);
  const lastError = data?.error ?? "";
  const recording = Boolean(data?.recording);

  root.innerHTML = `
    <div class="audio-card">
      <div class="audio-title">Browser microphone</div>
      <div class="audio-copy">Use this when the server-side microphone is unavailable. The recorder stops automatically after silence.</div>
      <button class="audio-button" data-audio-start ${enabled ? "" : "disabled"}>${recording ? "Listening..." : "Start browser mic"}</button>
      <button class="audio-stop" data-audio-stop ${recording ? "" : "disabled"}>Stop recording</button>
      ${lastError ? `<div class="audio-status error">${lastError}</div>` : `<div class="audio-status info">Press start, then speak normally.</div>`}
      <div class="audio-status info" data-audio-status style="display:none;"></div>
    </div>
  `;

  const startBtn = root.querySelector("[data-audio-start]");
  const stopBtn = root.querySelector("[data-audio-stop]");

  if (startBtn) {
    startBtn.onclick = async () => {
      if (!enabled) return;
      await startRecording({ root, setStateValue, config });
    };
  }
  if (stopBtn) {
    stopBtn.onclick = async () => {
      await stopRecording("Stopping...");
    };
  }

  if (!enabled) {
    return;
  }
}
"""


browser_audio_component = st.components.v2.component(
    "browser_audio_recorder",
    html=_BROWSER_AUDIO_HTML,
    css=_BROWSER_AUDIO_CSS,
    js=_BROWSER_AUDIO_JS,
)


def render_browser_audio_recorder(
    *,
    enabled: bool = True,
    error_message: str = "",
    recording: bool = False,
    key: str = "browser_audio_recorder",
):
    return browser_audio_component(
        key=key,
        data={
            "enabled": enabled,
            "error": error_message,
            "recording": recording,
            "config": {
                "silence_ms": 750,
                "min_speech_ms": 350,
                "threshold": 0.015,
                "max_ms": 30000,
            },
        },
        default={"audio_event": None},
        on_audio_event_change=lambda: None,
        width="stretch",
        height="content",
    )
