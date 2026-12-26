/**
 * Home Studio 3D — Browser-Native Web Audio Waveform Cutter & Studio Monitor DAW
 * Zero external CDN dependencies: supports Apple iPhone (.m4a AAC/ALAC, .caf, .mov)
 * conversion via local MIT-licensed FFmpeg.wasm (18k+ stars), file import,
 * live mic recording, built-in Rhodes demo loop, trim/cut/fade/normalize/undo,
 * lossless 16-bit PCM WAV export, and live 3D monitor CanvasTexture sync.
 */

import { convertToEditableWav } from "./iphone-converter.js?v=20261225r21";

function formatTime(sec) {
  if (!Number.isFinite(sec) || sec < 0) sec = 0;
  const mins = Math.floor(sec / 60);
  const rem = sec - mins * 60;
  const whole = Math.floor(rem);
  const tenths = Math.floor((rem - whole) * 10);
  return `${String(mins).padStart(2, "0")}:${String(whole).padStart(2, "0")}.${tenths}`;
}

function encodeWav16(audioBuffer) {
  const numCh = audioBuffer.numberOfChannels;
  const sampleRate = audioBuffer.sampleRate;
  const numFrames = audioBuffer.length;
  const bytesPerSample = 2;
  const blockAlign = numCh * bytesPerSample;
  const dataSize = numFrames * blockAlign;
  const buf = new ArrayBuffer(44 + dataSize);
  const view = new DataView(buf);

  const writeStr = (off, str) => {
    for (let i = 0; i < str.length; i++) view.setUint8(off + i, str.charCodeAt(i));
  };

  writeStr(0, "RIFF");
  view.setUint32(4, 36 + dataSize, true);
  writeStr(8, "WAVE");
  writeStr(12, "fmt ");
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true); // PCM
  view.setUint16(22, numCh, true);
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, sampleRate * blockAlign, true);
  view.setUint16(32, blockAlign, true);
  view.setUint16(34, 16, true);
  writeStr(36, "data");
  view.setUint32(40, dataSize, true);

  const channels = [];
  for (let c = 0; c < numCh; c++) channels.push(audioBuffer.getChannelData(c));

  let offset = 44;
  for (let i = 0; i < numFrames; i++) {
    for (let c = 0; c < numCh; c++) {
      let s = channels[c][i];
      if (!Number.isFinite(s)) s = 0;
      else if (s > 1) s = 1;
      else if (s < -1) s = -1;
      view.setInt16(offset, s < 0 ? s * 0x8000 : s * 0x7fff, true);
      offset += 2;
    }
  }
  return new Blob([buf], { type: "audio/wav" });
}

export class HomeAudioStudio {
  constructor({ rootEl, onStatus, onScreenDirty, onPlaybackLevel }) {
    this.rootEl = rootEl;
    this.onStatus = onStatus || (() => {});
    this.onScreenDirty = onScreenDirty || (() => {});
    this.onPlaybackLevel = onPlaybackLevel || (() => {});

    this.audioCtx = null;
    this.buffer = null;
    this.originalBuffer = null;
    this.undoStack = [];
    this.peaks = new Float32Array(0);
    this.trackName = "Warm_Study_Rhodes.wav";

    // Selection & view state in seconds
    this.selStart = 0;
    this.selEnd = 0;
    this.playhead = 0;
    this.zoom = 1;
    this.scrollOffset = 0;
    this.loopSelection = true;

    // Playback state
    this.isPlaying = false;
    this.playSeq = 0;
    this.sourceNode = null;
    this.analyser = null;
    this.analyserData = null;
    this.playStartCtxTime = 0;
    this.playStartOffset = 0;
    this.playRegionEnd = 0;
    this.liveLevel = 0;

    // Mic recording state
    this.isRecording = false;
    this.mediaRecorder = null;
    this.recordChunks = [];
    this.recordStream = null;

    // Drag state on waveform canvas
    this.dragMode = null; // "in" | "out" | "playhead" | "range"
    this.dragAnchorSec = 0;

    this._bindElements();
    this._bindEvents();
    this._createDemoTrack();

    this._tick = this._tick.bind(this);
    requestAnimationFrame(this._tick);
  }

  _ensureAudioCtx() {
    if (navigator.audioSession) {
      try {
        navigator.audioSession.type = "playback";
      } catch (_) {}
    }
    if (!this.audioCtx || this.audioCtx.state === "closed") {
      const AC = window.AudioContext || window.webkitAudioContext;
      this.audioCtx = new AC();
    }
    if (this.audioCtx.state === "suspended" || this.audioCtx.state === "interrupted") {
      this.audioCtx.resume().catch(() => {});
    }
    return this.audioCtx;
  }

  _bindElements() {
    const q = (sel) => this.rootEl.querySelector(sel);
    this.canvas = q("#studio-wave-canvas");
    this.ctx = this.canvas.getContext("2d");
    this.fileInput = q("#studio-file-input");
    this.iphoneInput = q("#studio-iphone-input");
    this.btnIphone = q("#studio-btn-iphone");
    this.convertOverlay = q("#studio-convert-overlay");
    this.convertMsg = q("#studio-convert-msg");
    this.convertPct = q("#studio-convert-pct");
    this.convertFill = q("#studio-convert-fill");
    this.trackTitleEl = q("#studio-track-title");
    this.trackMetaEl = q("#studio-track-meta");
    this.timeNowEl = q("#studio-time-now");
    this.timeSelEl = q("#studio-time-sel");
    this.vuFillL = q("#studio-vu-l");
    this.vuFillR = q("#studio-vu-r");
    this.zoomSlider = q("#studio-zoom");
    this.scrollSlider = q("#studio-scroll");
    this.btnPlay = q("#studio-btn-play");
    this.btnLoop = q("#studio-btn-loop");
    this.btnRecord = q("#studio-btn-record");
    this.btnUndo = q("#studio-btn-undo");
    this.dropZone = q("#studio-drop-zone");
  }

  _bindEvents() {
    const q = (sel) => this.rootEl.querySelector(sel);

    this.btnIphone.addEventListener("click", () => {
      this._ensureAudioCtx();
      this.iphoneInput.click();
    });
    this.iphoneInput.addEventListener("change", (e) => {
      const file = e.target.files?.[0];
      if (file) this.convertIPhoneFile(file);
      this.iphoneInput.value = "";
    });

    q("#studio-btn-import").addEventListener("click", () => {
      this._ensureAudioCtx();
      this.fileInput.click();
    });
    this.fileInput.addEventListener("change", (e) => {
      const file = e.target.files?.[0];
      if (file) this.loadFile(file);
      this.fileInput.value = "";
    });

    q("#studio-btn-demo").addEventListener("click", () => {
      this.stop();
      this._createDemoTrack();
      this.onStatus("已載入書房暖調電鋼琴範例音軌，拖曳綠線即可剪聲");
    });

    this.btnRecord.addEventListener("click", () => this.toggleRecording());
    this.btnPlay.addEventListener("click", () => this.togglePlay(true));
    q("#studio-btn-stop").addEventListener("click", () => {
      this.stop();
      this.playhead = this.selStart;
      this._renderWaveform();
      this._updateTimeUI();
      this.onScreenDirty();
    });

    this.btnLoop.addEventListener("click", () => {
      this.loopSelection = !this.loopSelection;
      this.btnLoop.classList.toggle("is-on", this.loopSelection);
      this.btnLoop.setAttribute("aria-pressed", String(this.loopSelection));
    });

    q("#studio-btn-trim").addEventListener("click", () => this.trimKeepSelection());
    q("#studio-btn-cut").addEventListener("click", () => this.cutOutSelection());
    q("#studio-btn-fadein").addEventListener("click", () => this.applyFade("in"));
    q("#studio-btn-fadeout").addEventListener("click", () => this.applyFade("out"));
    q("#studio-btn-norm").addEventListener("click", () => this.normalizeAudio());
    this.btnUndo.addEventListener("click", () => this.undo());
    q("#studio-btn-export").addEventListener("click", () => this.exportWav());

    this.zoomSlider.addEventListener("input", () => {
      this.zoom = Number(this.zoomSlider.value) || 1;
      const maxScroll = Math.max(0, 1 - 1 / this.zoom);
      this.scrollOffset = Math.min(this.scrollOffset, maxScroll);
      this.scrollSlider.max = String(maxScroll);
      this.scrollSlider.value = String(this.scrollOffset);
      this.scrollSlider.disabled = maxScroll <= 0.001;
      this._renderWaveform();
    });

    this.scrollSlider.addEventListener("input", () => {
      this.scrollOffset = Number(this.scrollSlider.value) || 0;
      this._renderWaveform();
    });

    // Drag-and-drop audio file onto studio monitor
    ["dragenter", "dragover"].forEach((ev) => {
      this.dropZone.addEventListener(ev, (e) => {
        e.preventDefault();
        this.dropZone.classList.add("is-dragover");
      });
    });
    ["dragleave", "drop"].forEach((ev) => {
      this.dropZone.addEventListener(ev, (e) => {
        e.preventDefault();
        this.dropZone.classList.remove("is-dragover");
      });
    });
    this.dropZone.addEventListener("drop", (e) => {
      const file = e.dataTransfer?.files?.[0];
      if (file) this.loadFile(file);
    });

    // Waveform pointer interaction (handles + scrub + range drag)
    const getSecFromClientX = (clientX) => {
      if (!this.buffer) return 0;
      const rect = this.canvas.getBoundingClientRect();
      const frac = Math.min(1, Math.max(0, (clientX - rect.left) / Math.max(1, rect.width)));
      const viewDur = this.buffer.duration / this.zoom;
      const viewStart = this.scrollOffset * this.buffer.duration;
      return Math.min(this.buffer.duration, Math.max(0, viewStart + frac * viewDur));
    };

    const getPxFromSec = (sec) => {
      if (!this.buffer || this.buffer.duration <= 0) return 0;
      const rect = this.canvas.getBoundingClientRect();
      const viewDur = this.buffer.duration / this.zoom;
      const viewStart = this.scrollOffset * this.buffer.duration;
      return ((sec - viewStart) / viewDur) * rect.width;
    };

    this.canvas.addEventListener("pointerdown", (e) => {
      if (!this.buffer) return;
      this.canvas.setPointerCapture(e.pointerId);
      const rect = this.canvas.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const inX = getPxFromSec(this.selStart);
      const outX = getPxFromSec(this.selEnd);
      const sec = getSecFromClientX(e.clientX);

      if (Math.abs(x - inX) <= 16) {
        this.dragMode = "in";
      } else if (Math.abs(x - outX) <= 16) {
        this.dragMode = "out";
      } else if (e.shiftKey) {
        this.dragMode = "range";
        this.dragAnchorSec = sec;
        this.selStart = sec;
        this.selEnd = sec;
      } else {
        this.dragMode = "playhead";
        this.playhead = sec;
        if (this.isPlaying) {
          this.stop();
          this.play(this.playhead, this.selEnd > this.playhead ? this.selEnd : this.buffer.duration);
        }
      }
      this._renderWaveform();
      this._updateTimeUI();
      this.onScreenDirty();
    });

    this.canvas.addEventListener("pointermove", (e) => {
      if (!this.buffer) return;
      const rect = this.canvas.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const inX = getPxFromSec(this.selStart);
      const outX = getPxFromSec(this.selEnd);

      if (!this.dragMode) {
        this.canvas.style.cursor = (Math.abs(x - inX) <= 16 || Math.abs(x - outX) <= 16) ? "ew-resize" : "pointer";
        return;
      }

      const sec = getSecFromClientX(e.clientX);
      const minGap = Math.min(0.08, this.buffer.duration * 0.02);

      if (this.dragMode === "in") {
        this.selStart = Math.min(sec, this.selEnd - minGap);
        if (this.playhead < this.selStart) this.playhead = this.selStart;
      } else if (this.dragMode === "out") {
        this.selEnd = Math.max(sec, this.selStart + minGap);
        if (this.playhead > this.selEnd) this.playhead = this.selStart;
      } else if (this.dragMode === "range") {
        this.selStart = Math.min(this.dragAnchorSec, sec);
        this.selEnd = Math.max(this.dragAnchorSec, sec);
        this.playhead = this.selStart;
      } else if (this.dragMode === "playhead") {
        this.playhead = sec;
      }

      this._renderWaveform();
      this._updateTimeUI();
      this.onScreenDirty();
    });

    const endDrag = () => {
      this.dragMode = null;
    };
    this.canvas.addEventListener("pointerup", endDrag);
    this.canvas.addEventListener("pointercancel", endDrag);

    // Spacebar shortcut in capture phase so focused buttons or synthetic repeats never double-toggle!
    const isSpace = (e) => e.code === "Space" || e.key === " ";
    let spaceHeld = false;
    window.addEventListener("keydown", (e) => {
      if (this.rootEl.hidden) return;
      if (isSpace(e) && document.activeElement?.tagName !== "INPUT") {
        e.preventDefault();
        e.stopPropagation();
        if (document.activeElement && typeof document.activeElement.blur === "function") {
          document.activeElement.blur();
        }
        if (!e.repeat && !spaceHeld) {
          spaceHeld = true;
          this.togglePlay(true);
        }
      }
    }, true);
    window.addEventListener("keyup", (e) => {
      if (isSpace(e)) {
        spaceHeld = false;
        if (!this.rootEl.hidden && document.activeElement?.tagName !== "INPUT") {
          e.preventDefault();
          e.stopPropagation();
        }
      }
    }, true);
    window.addEventListener("blur", () => {
      spaceHeld = false;
    });

    // Unlock AudioContext on any pointer interaction inside the console (important for iPhone/Safari)
    this.rootEl.addEventListener("pointerdown", () => {
      if (this.audioCtx && (this.audioCtx.state === "suspended" || this.audioCtx.state === "interrupted")) {
        this.audioCtx.resume().catch(() => {});
      }
    }, { passive: true });

    window.addEventListener("resize", () => this._renderWaveform());
  }

  /**
   * Generate a warm cozy Lo-Fi Rhodes electric-piano loop (8s stereo) so users can test cutting immediately!
   */
  _createDemoTrack() {
    const sr = 44100;
    const dur = 8.0;
    const len = Math.floor(sr * dur);
    const offline = new OfflineAudioContext(2, len, sr);
    const buf = offline.createBuffer(2, len, sr);
    const L = buf.getChannelData(0);
    const R = buf.getChannelData(1);

    // Cozy jazz-lofi chord progression: Cmaj9 -> Am9 -> Fmaj9 -> G13
    const chords = [
      { t: 0.0, notes: [261.63, 329.63, 392.00, 493.88, 587.33] },
      { t: 2.0, notes: [220.00, 261.63, 329.63, 392.00, 493.88] },
      { t: 4.0, notes: [174.61, 220.00, 261.63, 329.63, 392.00] },
      { t: 6.0, notes: [196.00, 246.94, 329.63, 349.23, 440.00] }
    ];

    for (const ch of chords) {
      const startSample = Math.floor(ch.t * sr);
      const chordLen = Math.floor(2.15 * sr);
      for (let nIdx = 0; nIdx < ch.notes.length; nIdx++) {
        const freq = ch.notes[nIdx];
        const strumDelay = Math.floor(nIdx * 0.032 * sr);
        const pan = -0.35 + (nIdx / (ch.notes.length - 1)) * 0.7;
        const gL = Math.cos((pan + 1) * Math.PI * 0.25);
        const gR = Math.sin((pan + 1) * Math.PI * 0.25);
        for (let i = 0; i < chordLen; i++) {
          const idx = startSample + strumDelay + i;
          if (idx >= len) break;
          const t = i / sr;
          const env = (1 - Math.exp(-t * 55)) * Math.exp(-t * 1.45);
          const trem = 0.90 + 0.10 * Math.sin(2 * Math.PI * 3.8 * t);
          const val = (
            Math.sin(2 * Math.PI * freq * t) * 0.68 +
            Math.sin(2 * Math.PI * freq * 2 * t) * 0.22 * Math.exp(-t * 3.5) +
            Math.sin(2 * Math.PI * freq * 3 * t) * 0.08 * Math.exp(-t * 6.0)
          ) * env * trem * 0.145;
          L[idx] += val * gL;
          R[idx] += val * gR;
        }
      }
    }

    // Gentle warm bass pulse on beats
    const bassNotes = [130.81, 110.0, 87.31, 98.0];
    for (let b = 0; b < 4; b++) {
      const freq = bassNotes[b];
      const s0 = Math.floor(b * 2.0 * sr);
      for (let i = 0; i < Math.floor(1.9 * sr); i++) {
        const idx = s0 + i;
        if (idx >= len) break;
        const t = i / sr;
        const env = (1 - Math.exp(-t * 35)) * Math.exp(-t * 1.2);
        const v = Math.sin(2 * Math.PI * freq * t) * env * 0.18;
        L[idx] += v;
        R[idx] += v;
      }
    }

    this.trackName = "Warm_Study_Rhodes.wav";
    this.originalBuffer = buf;
    this.undoStack = [];
    this._setBuffer(buf, true);
  }

  _setConvertOverlay(visible, msg = "", pct = 0) {
    if (!this.convertOverlay) return;
    this.convertOverlay.hidden = !visible;
    if (visible) {
      this.convertMsg.textContent = msg;
      const clamped = Math.max(0, Math.min(100, Math.round(pct)));
      this.convertPct.textContent = `${clamped}%`;
      this.convertFill.style.width = `${clamped}%`;
    }
  }

  async convertIPhoneFile(file) {
    try {
      this.stop();
      this.btnIphone.disabled = true;
      this._setConvertOverlay(true, `準備透過 FFmpeg.wasm 轉換「${file.name}」…`, 6);

      const { wavArrayBuffer, wavFileName } = await convertToEditableWav(file, {
        onStage: (msg, pct) => this._setConvertOverlay(true, msg, pct),
        onProgress: (pct) => {
          const scaled = 56 + Math.round(pct * 0.38);
          this._setConvertOverlay(true, "FFmpeg.wasm 正在轉成無損 WAV…", scaled);
        }
      });

      this._setConvertOverlay(true, "轉檔完成，正載入可剪裁波形…", 95);
      const ctx = this._ensureAudioCtx();
      const decoded = await ctx.decodeAudioData(wavArrayBuffer.slice(0));
      this.trackName = wavFileName;
      this.originalBuffer = decoded;
      this.undoStack = [];
      this._setBuffer(decoded, true);
      this._setConvertOverlay(false);
      this.onStatus(`已用 FFmpeg.wasm 轉成無損 WAV「${wavFileName}」（${formatTime(decoded.duration)}），可以直接剪裁！`);
    } catch (err) {
      console.error("FFmpeg iPhone convert failed:", err);
      // Graceful fallback to browser native decoder if available
      try {
        const ctx = this._ensureAudioCtx();
        const decoded = await ctx.decodeAudioData(await file.arrayBuffer());
        const wavName = `${(file.name || "iPhone_Recording").replace(/\.[^.]+$/, "")}.wav`;
        this.trackName = wavName;
        this.originalBuffer = decoded;
        this.undoStack = [];
        this._setBuffer(decoded, true);
        this._setConvertOverlay(false);
        this.onStatus(`已轉成可剪裁 WAV「${wavName}」（${formatTime(decoded.duration)}）`);
      } catch (nativeErr) {
        console.error("Native audio decode fallback also failed:", nativeErr);
        this._setConvertOverlay(false);
        this.onStatus("轉換呢個檔案失敗，請確認檔案未損毀（支援 iPhone .m4a / ALAC / .caf / .mov）");
      }
    } finally {
      this.btnIphone.disabled = false;
    }
  }

  async loadFile(file) {
    const ext = (file.name || "").toLowerCase().split(".").pop();
    // Apple Lossless .m4a / .caf / .mov often need FFmpeg.wasm — try native first for non-caf/mov, auto-fallback to FFmpeg.wasm!
    if (ext === "caf" || ext === "mov" || ext === "amr" || ext === "3gp") {
      return this.convertIPhoneFile(file);
    }
    try {
      this.stop();
      const ctx = this._ensureAudioCtx();
      const arr = await file.arrayBuffer();
      const decoded = await ctx.decodeAudioData(arr);
      this.trackName = file.name || "Untitled_Audio.wav";
      this.originalBuffer = decoded;
      this.undoStack = [];
      this._setBuffer(decoded, true);
      this.onStatus(`已匯入「${this.trackName}」（${formatTime(decoded.duration)}）`);
    } catch (err) {
      console.warn("Native decodeAudioData failed, falling back to FFmpeg.wasm:", err);
      return this.convertIPhoneFile(file);
    }
  }

  async toggleRecording() {
    if (this.isRecording) {
      this.mediaRecorder?.stop();
      return;
    }
    if (!navigator.mediaDevices?.getUserMedia) {
      this.onStatus("呢個瀏覽器暫時唔支援咪高峰錄音，請直接匯入音檔");
      return;
    }
    try {
      this.stop();
      this.recordStream = await navigator.mediaDevices.getUserMedia({ audio: true });
      this.recordChunks = [];
      this.mediaRecorder = new MediaRecorder(this.recordStream);
      this.mediaRecorder.ondataavailable = (e) => {
        if (e.data.size > 0) this.recordChunks.push(e.data);
      };
      this.mediaRecorder.onstop = async () => {
        this.isRecording = false;
        this.btnRecord.classList.remove("is-rec");
        this.btnRecord.textContent = "● 錄音";
        this.recordStream?.getTracks().forEach((t) => t.stop());
        const blob = new Blob(this.recordChunks, { type: this.mediaRecorder.mimeType || "audio/webm" });
        const ctx = this._ensureAudioCtx();
        try {
          const decoded = await ctx.decodeAudioData(await blob.arrayBuffer());
          this.trackName = `Home_Recording_${new Date().toTimeString().slice(0, 5).replace(":", "")}.wav`;
          this.originalBuffer = decoded;
          this.undoStack = [];
          this._setBuffer(decoded, true);
          this.onStatus(`錄音完成（${formatTime(decoded.duration)}），可以開始剪輯！`);
        } catch (err) {
          console.error(err);
          this.onStatus("錄音解碼失敗，請再試一次");
        }
      };
      this.mediaRecorder.start();
      this.isRecording = true;
      this.btnRecord.classList.add("is-rec");
      this.btnRecord.textContent = "■ 停止錄音";
      this.onStatus("正喺度透過書房咪高峰錄音中… 再撳一次停止");
    } catch (err) {
      console.error("Mic permission error:", err);
      this.onStatus("未取得咪高峰權限，請喺瀏覽器允許存取咪高峰或直接匯入音檔");
    }
  }

  _setBuffer(buf, resetView = false) {
    this.buffer = buf;
    this._computePeaks();
    this.zoom = 1;
    this.scrollOffset = 0;
    this.zoomSlider.value = "1";
    this.scrollSlider.value = "0";
    this.scrollSlider.max = "0";
    this.scrollSlider.disabled = true;
    if (resetView) {
      this.selStart = buf.duration * 0.10;
      this.selEnd = buf.duration * 0.90;
      this.playhead = this.selStart;
    } else {
      this.selStart = 0;
      this.selEnd = buf.duration;
      this.playhead = 0;
    }
    this.trackTitleEl.textContent = this.trackName;
    this.trackMetaEl.textContent = `${buf.numberOfChannels === 2 ? "Stereo" : "Mono"} · ${(buf.sampleRate / 1000).toFixed(1)}kHz · ${formatTime(buf.duration)}`;
    this.btnUndo.disabled = this.undoStack.length === 0;
    this._updateTimeUI();
    this._renderWaveform();
    this.onScreenDirty();
  }

  _computePeaks() {
    if (!this.buffer) return;
    const buckets = 900;
    const peaks = new Float32Array(buckets);
    const ch0 = this.buffer.getChannelData(0);
    const ch1 = this.buffer.numberOfChannels > 1 ? this.buffer.getChannelData(1) : ch0;
    const step = Math.max(1, Math.floor(ch0.length / buckets));
    for (let i = 0; i < buckets; i++) {
      let max = 0;
      const start = i * step;
      const end = Math.min(ch0.length, start + step);
      for (let j = start; j < end; j += Math.max(1, Math.floor(step / 48))) {
        const a = Math.max(Math.abs(ch0[j]), Math.abs(ch1[j]));
        if (a > max) max = a;
      }
      peaks[i] = max;
    }
    this.peaks = peaks;
  }

  _pushUndo() {
    if (!this.buffer) return;
    this.undoStack.push({
      buffer: this.buffer,
      selStart: this.selStart,
      selEnd: this.selEnd
    });
    if (this.undoStack.length > 15) this.undoStack.shift();
    this.btnUndo.disabled = false;
  }

  undo() {
    if (!this.undoStack.length) return;
    this.stop();
    const prev = this.undoStack.pop();
    this.buffer = prev.buffer;
    this._computePeaks();
    this.zoom = 1;
    this.scrollOffset = 0;
    this.zoomSlider.value = "1";
    this.scrollSlider.value = "0";
    this.scrollSlider.max = "0";
    this.scrollSlider.disabled = true;
    this.selStart = Math.max(0, Math.min(prev.selStart, this.buffer.duration));
    this.selEnd = Math.max(this.selStart, Math.min(prev.selEnd, this.buffer.duration));
    this.playhead = this.selStart;
    this.trackMetaEl.textContent = `${this.buffer.numberOfChannels === 2 ? "Stereo" : "Mono"} · ${(this.buffer.sampleRate / 1000).toFixed(1)}kHz · ${formatTime(this.buffer.duration)}`;
    this.btnUndo.disabled = this.undoStack.length === 0;
    this._updateTimeUI();
    this._renderWaveform();
    this.onScreenDirty();
    this.onStatus("已撤銷上一步剪輯");
  }

  _cloneBuffer(src) {
    const ctx = this._ensureAudioCtx();
    const out = ctx.createBuffer(src.numberOfChannels, src.length, src.sampleRate);
    for (let c = 0; c < src.numberOfChannels; c++) {
      out.getChannelData(c).set(src.getChannelData(c));
    }
    return out;
  }

  trimKeepSelection() {
    if (!this.buffer) return;
    const len = this.buffer.length;
    const sr = this.buffer.sampleRate;
    const s0 = Math.max(0, Math.min(len - 1, Math.floor(this.selStart * sr)));
    const s1 = Math.max(s0, Math.min(len, Math.floor(this.selEnd * sr)));
    if (s1 - s0 < 128) {
      this.onStatus("選取區間太短，請拉闊少少再裁剪");
      return;
    }
    this.stop();
    this._pushUndo();
    const ctx = this._ensureAudioCtx();
    const out = ctx.createBuffer(this.buffer.numberOfChannels, s1 - s0, sr);
    for (let c = 0; c < this.buffer.numberOfChannels; c++) {
      out.getChannelData(c).set(this.buffer.getChannelData(c).subarray(s0, s1));
    }
    this._setBuffer(out, false);
    this.onStatus(`已保留選取區間，新長度 ${formatTime(out.duration)}`);
  }

  cutOutSelection() {
    if (!this.buffer) return;
    const len = this.buffer.length;
    const sr = this.buffer.sampleRate;
    const s0 = Math.max(0, Math.min(len - 1, Math.floor(this.selStart * sr)));
    const s1 = Math.max(s0, Math.min(len, Math.floor(this.selEnd * sr)));
    const remain = len - (s1 - s0);
    if (s1 - s0 < 128 || remain < 256) {
      this.onStatus("不能剪走整條音軌，請縮細選區再剪走中間部分");
      return;
    }
    this.stop();
    this._pushUndo();
    const ctx = this._ensureAudioCtx();
    const out = ctx.createBuffer(this.buffer.numberOfChannels, remain, sr);
    const fadeLen = Math.min(Math.floor(sr * 0.005), s0, len - s1);
    for (let c = 0; c < this.buffer.numberOfChannels; c++) {
      const src = this.buffer.getChannelData(c);
      const dst = out.getChannelData(c);
      if (s0 > 0) dst.set(src.subarray(0, s0), 0);
      if (s1 < len) dst.set(src.subarray(s1), s0);
      // 5ms micro-smooth at splice point to prevent audible clicks
      for (let i = 0; i < fadeLen; i++) {
        const g = i / Math.max(1, fadeLen);
        if (s0 - fadeLen + i >= 0) dst[s0 - fadeLen + i] *= (1 - 0.5 * g);
        if (s0 + i < dst.length) dst[s0 + i] *= (0.5 + 0.5 * g);
      }
    }
    this._setBuffer(out, false);
    this.onStatus(`已剪走選區並平滑接合，新長度 ${formatTime(out.duration)}`);
  }

  applyFade(dir) {
    if (!this.buffer) return;
    this.stop();
    this._pushUndo();
    const out = this._cloneBuffer(this.buffer);
    const sr = out.sampleRate;
    let s0 = Math.max(0, Math.min(out.length - 1, Math.floor(this.selStart * sr)));
    let s1 = Math.max(s0, Math.min(out.length, Math.floor(this.selEnd * sr)));
    // If whole track is selected, apply a musical 1.2s fade at the start/end
    if (s0 <= 16 && s1 >= out.length - 16) {
      const defaultFade = Math.min(Math.floor(sr * 1.2), Math.floor(out.length * 0.4));
      if (dir === "in") {
        s0 = 0;
        s1 = defaultFade;
      } else {
        s0 = out.length - defaultFade;
        s1 = out.length;
      }
    }
    const span = Math.max(1, s1 - s0);
    for (let c = 0; c < out.numberOfChannels; c++) {
      const data = out.getChannelData(c);
      for (let i = 0; i < span; i++) {
        const frac = i / span;
        // Smooth cosine ease curve
        const gain = dir === "in"
          ? 0.5 - 0.5 * Math.cos(Math.PI * frac)
          : 0.5 + 0.5 * Math.cos(Math.PI * frac);
        data[s0 + i] *= gain;
      }
    }
    this._setBuffer(out, false);
    this.selStart = s0 / sr;
    this.selEnd = s1 / sr;
    this._renderWaveform();
    this._updateTimeUI();
    this.onScreenDirty();
    this.onStatus(dir === "in" ? "已加入平滑淡入效果" : "已加入平滑淡出效果");
  }

  normalizeAudio() {
    if (!this.buffer) return;
    this.stop();
    this._pushUndo();
    const out = this._cloneBuffer(this.buffer);
    let maxPeak = 0;
    for (let c = 0; c < out.numberOfChannels; c++) {
      const data = out.getChannelData(c);
      for (let i = 0; i < data.length; i++) {
        const a = Math.abs(data[i]);
        if (a > maxPeak) maxPeak = a;
      }
    }
    if (maxPeak > 1e-5) {
      const scale = 0.94 / maxPeak;
      for (let c = 0; c < out.numberOfChannels; c++) {
        const data = out.getChannelData(c);
        for (let i = 0; i < data.length; i++) data[i] *= scale;
      }
    }
    this._setBuffer(out, false);
    this.onStatus("已完成音量標準化（-0.5 dB 峰值）");
  }

  exportWav() {
    if (!this.buffer) return;
    const blob = encodeWav16(this.buffer);
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    const base = this.trackName.replace(/\.[^.]+$/, "");
    a.href = url;
    a.download = `${base}_edited.wav`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 4000);
    this.onStatus(`已匯出無損 WAV：${base}_edited.wav`);
  }

  togglePlay(useSelection = true) {
    if (this.isPlaying) {
      this.stop();
    } else if (this.buffer) {
      const dur = this.buffer.duration;
      const selStart = Math.max(0, Math.min(this.selStart, dur));
      const selEnd = Math.max(selStart, Math.min(this.selEnd, dur));
      const margin = Math.min(0.05, Math.max(0.01, (selEnd - selStart) * 0.1));
      const start = useSelection
        ? (this.playhead >= selStart && this.playhead < selEnd - margin ? this.playhead : selStart)
        : Math.max(0, Math.min(this.playhead, Math.max(0, dur - 0.02)));
      const end = useSelection ? selEnd : dur;
      this.play(start, end);
    }
  }

  async play(offsetSec, endSec) {
    if (!this.buffer || this.buffer.duration <= 0) return;
    this.stop();
    const mySeq = ++this.playSeq;

    try {
      const ctx = this._ensureAudioCtx();
      if (ctx.state === "suspended" || ctx.state === "interrupted") {
        await ctx.resume();
      }
      if (mySeq !== this.playSeq || !this.buffer) return;

      const dur = this.buffer.duration;
      const selStart = Math.max(0, Math.min(this.selStart, dur));
      const selEnd = Math.max(selStart, Math.min(this.selEnd, dur));
      const isFullTrack = selStart <= 0.002 && selEnd >= dur - 0.002;

      const safeEnd = Math.max(Math.min(dur, 0.02), Math.min(endSec, dur));
      const maxStart = Math.max(0, safeEnd - Math.min(0.02, safeEnd * 0.25));
      const safeStart = Math.max(0, Math.min(offsetSec, maxStart));

      const src = ctx.createBufferSource();
      src.buffer = this.buffer;

      const analyser = ctx.createAnalyser();
      analyser.fftSize = 256;
      this.analyserData = new Uint8Array(analyser.frequencyBinCount);

      src.connect(analyser);
      analyser.connect(ctx.destination);

      if (this.loopSelection) {
        src.loop = true;
        if (isFullTrack) {
          // Standard Web Audio full-buffer loop (avoids WebKit/Safari bug when loopEnd === buffer.duration)
          src.loopStart = 0;
          src.loopEnd = 0;
        } else {
          const loopStart = Math.max(0, Math.min(selStart, Math.max(0, dur - 0.02)));
          const loopEnd = Math.min(dur, Math.max(loopStart + 0.02, selEnd));
          src.loopStart = loopStart;
          src.loopEnd = loopEnd;
        }
        src.start(0, safeStart);
      } else {
        const playDur = Math.max(0.01, safeEnd - safeStart);
        src.start(0, safeStart, playDur);
      }

      this.sourceNode = src;
      this.analyser = analyser;
      this.playStartCtxTime = ctx.currentTime;
      this.playStartOffset = safeStart;
      this.playRegionEnd = safeEnd;
      this.isPlaying = true;
      this.btnPlay.textContent = "❚❚ 暫停";
      this.btnPlay.classList.add("is-playing");

      src.onended = () => {
        if (this.sourceNode === src && !this.loopSelection) {
          this.isPlaying = false;
          this.sourceNode = null;
          this.playhead = this.selStart;
          this.liveLevel = 0;
          this.btnPlay.textContent = "▶ 播放選區";
          this.btnPlay.classList.remove("is-playing");
          this._updateVU(0);
          this._renderWaveform();
          this._updateTimeUI();
          this.onPlaybackLevel(false, 0);
          this.onScreenDirty();
        }
      };
    } catch (err) {
      console.error("Audio playback error:", err);
      this.stop();
      this.onStatus("播放時遇到瀏覽器音訊限制，請再點擊一次「▶ 播放選區」");
    }
  }

  stop() {
    this.playSeq++;
    if (this.sourceNode) {
      try {
        this.sourceNode.onended = null;
        this.sourceNode.stop();
        this.sourceNode.disconnect();
      } catch (_) {}
      this.sourceNode = null;
    }
    this.isPlaying = false;
    this.liveLevel = 0;
    this.btnPlay.textContent = "▶ 播放選區";
    this.btnPlay.classList.remove("is-playing");
    this._updateVU(0);
    this.onPlaybackLevel(false, 0);
  }

  _updateTimeUI() {
    this.timeNowEl.textContent = formatTime(this.playhead);
    const selDur = Math.max(0, this.selEnd - this.selStart);
    this.timeSelEl.textContent = `選區 ${formatTime(this.selStart)} – ${formatTime(this.selEnd)}（${formatTime(selDur)}）`;
  }

  _updateVU(level) {
    const pctL = Math.min(100, Math.round(level * 100));
    const pctR = Math.min(100, Math.round(level * (94 + Math.sin(performance.now() * 0.02) * 6)));
    this.vuFillL.style.width = `${pctL}%`;
    this.vuFillR.style.width = `${pctR}%`;
  }

  _tick() {
    requestAnimationFrame(this._tick);
    if (!this.isPlaying || !this.audioCtx || !this.buffer) return;

    const elapsed = this.audioCtx.currentTime - this.playStartCtxTime;
    if (this.loopSelection) {
      const span = Math.max(0.05, this.selEnd - this.selStart);
      const rel = (this.playStartOffset - this.selStart + elapsed) % span;
      this.playhead = this.selStart + (rel < 0 ? rel + span : rel);
    } else {
      this.playhead = Math.min(this.playRegionEnd, this.playStartOffset + elapsed);
    }

    let rms = 0;
    if (this.analyser && this.analyserData) {
      this.analyser.getByteTimeDomainData(this.analyserData);
      let sum = 0;
      for (let i = 0; i < this.analyserData.length; i++) {
        const v = (this.analyserData[i] - 128) / 128;
        sum += v * v;
      }
      rms = Math.min(1, Math.sqrt(sum / this.analyserData.length) * 3.1);
    }
    this.liveLevel = rms;
    this._updateVU(rms);
    this._updateTimeUI();
    this._renderWaveform();
    this.onPlaybackLevel(true, rms);
    this.onScreenDirty();
  }

  _renderWaveform() {
    if (!this.canvas || !this.ctx || !this.buffer || !this.canvas.parentElement) return;
    const rect = this.canvas.parentElement.getBoundingClientRect();
    if (rect.width < 10 || rect.height < 10) return;

    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = Math.round(rect.width * dpr);
    const h = Math.round(rect.height * dpr);
    if (this.canvas.width !== w || this.canvas.height !== h) {
      this.canvas.width = w;
      this.canvas.height = h;
    }

    const ctx = this.ctx;
    ctx.save();
    ctx.scale(dpr, dpr);
    const cw = rect.width;
    const ch = rect.height;
    const rulerH = 20;
    const waveTop = rulerH;
    const waveH = ch - rulerH;
    const midY = waveTop + waveH * 0.5;

    // Background
    ctx.fillStyle = "#171411";
    ctx.fillRect(0, 0, cw, ch);

    // Top time ruler
    ctx.fillStyle = "#221E1A";
    ctx.fillRect(0, 0, cw, rulerH);

    const dur = Math.max(0.001, this.buffer.duration);
    const viewDur = dur / this.zoom;
    const viewStart = this.scrollOffset * dur;
    const secToX = (s) => ((s - viewStart) / viewDur) * cw;

    // Time ticks
    const tickStep = viewDur <= 3 ? 0.5 : viewDur <= 10 ? 1 : viewDur <= 30 ? 5 : 10;
    ctx.fillStyle = "rgba(250, 249, 245, 0.48)";
    ctx.strokeStyle = "rgba(250, 249, 245, 0.10)";
    ctx.font = "500 10px 'Plus Jakarta Sans', sans-serif";
    const firstTick = Math.ceil(viewStart / tickStep) * tickStep;
    for (let t = firstTick; t <= viewStart + viewDur; t += tickStep) {
      const tx = secToX(t);
      ctx.beginPath();
      ctx.moveTo(tx, rulerH - 5);
      ctx.lineTo(tx, ch);
      ctx.stroke();
      ctx.fillText(formatTime(t), tx + 4, 13);
    }

    // Selected region background highlight (deep botanical pine glow)
    const xIn = Math.max(0, Math.min(cw, secToX(this.selStart)));
    const xOut = Math.max(0, Math.min(cw, secToX(this.selEnd)));
    ctx.fillStyle = "rgba(52, 132, 98, 0.22)";
    ctx.fillRect(xIn, waveTop, Math.max(0, xOut - xIn), waveH);

    // Center line
    ctx.strokeStyle = "rgba(250, 249, 245, 0.12)";
    ctx.beginPath();
    ctx.moveTo(0, midY);
    ctx.lineTo(cw, midY);
    ctx.stroke();

    // Waveform bars
    const barW = 2.5;
    const gap = 1.5;
    const stride = barW + gap;
    const numBars = Math.floor(cw / stride);
    const totalBuckets = this.peaks.length;

    for (let i = 0; i < numBars; i++) {
      const bx = i * stride;
      const t = viewStart + (bx / cw) * viewDur;
      const bIdx = Math.min(totalBuckets - 1, Math.max(0, Math.floor((t / dur) * totalBuckets)));
      const amp = this.peaks[bIdx] || 0;
      const barH = Math.max(2, amp * (waveH * 0.84));
      const inSel = t >= this.selStart && t <= this.selEnd;
      ctx.fillStyle = inSel ? "#F0B660" : "rgba(214, 198, 178, 0.32)";
      ctx.fillRect(bx, midY - barH * 0.5, barW, barH);
    }

    // Trim In & Out Handles
    const drawHandle = (hx, label) => {
      if (hx < -8 || hx > cw + 8) return;
      ctx.fillStyle = "#4EE0A0";
      ctx.fillRect(hx - 1.5, waveTop, 3, waveH);
      ctx.beginPath();
      ctx.roundRect(hx - 12, waveTop + 3, 24, 16, 4);
      ctx.fill();
      ctx.fillStyle = "#10281E";
      ctx.font = "700 9px 'Plus Jakarta Sans', sans-serif";
      ctx.textAlign = "center";
      ctx.fillText(label, hx, waveTop + 14);
      ctx.textAlign = "left";
    };
    drawHandle(xIn, "IN");
    drawHandle(xOut, "OUT");

    // Playhead cursor
    const px = secToX(this.playhead);
    if (px >= 0 && px <= cw) {
      ctx.fillStyle = "#FAF9F5";
      ctx.fillRect(px - 1, rulerH, 2, waveH);
      ctx.beginPath();
      ctx.moveTo(px - 5, rulerH);
      ctx.lineTo(px + 5, rulerH);
      ctx.lineTo(px, rulerH + 7);
      ctx.closePath();
      ctx.fill();
    }

    ctx.restore();
  }

  /**
   * Paint live simplified DAW state onto the 3D Monitor CanvasTexture so the 3D room screen stays alive!
   */
  drawTo3DMonitorCanvas(ctx, w, h) {
    ctx.fillStyle = "#181512";
    ctx.fillRect(0, 0, w, h);

    // Top bar
    ctx.fillStyle = "#25201B";
    ctx.fillRect(0, 0, w, 34);
    ctx.fillStyle = "#4EE0A0";
    ctx.beginPath();
    ctx.arc(20, 17, 5, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = "#FAF9F5";
    ctx.font = "600 14px sans-serif";
    ctx.fillText(`HOME STUDIO DAW · ${this.trackName.slice(0, 24)}`, 34, 22);

    // Live time on right
    ctx.fillStyle = "#F0B660";
    ctx.textAlign = "right";
    ctx.fillText(formatTime(this.playhead), w - 16, 22);
    ctx.textAlign = "left";

    // Waveform area
    const padX = 20;
    const topY = 48;
    const waveW = w - padX * 2;
    const waveH = h - 98;
    const midY = topY + waveH * 0.5;

    ctx.fillStyle = "#12100E";
    ctx.fillRect(padX, topY, waveW, waveH);

    if (this.buffer && this.peaks.length) {
      const dur = Math.max(0.001, this.buffer.duration);
      const xIn = padX + (this.selStart / dur) * waveW;
      const xOut = padX + (this.selEnd / dur) * waveW;
      ctx.fillStyle = "rgba(46, 128, 92, 0.28)";
      ctx.fillRect(xIn, topY, Math.max(0, xOut - xIn), waveH);

      const bars = 110;
      const bw = waveW / bars;
      for (let i = 0; i < bars; i++) {
        const idx = Math.floor((i / bars) * this.peaks.length);
        const amp = this.peaks[idx] || 0;
        const bh = Math.max(3, amp * waveH * 0.82);
        const bx = padX + i * bw;
        const inSel = bx >= xIn && bx <= xOut;
        ctx.fillStyle = inSel ? "#F2B65C" : "rgba(180, 166, 148, 0.35)";
        ctx.fillRect(bx, midY - bh * 0.5, Math.max(1.5, bw - 1.5), bh);
      }

      // Handles & playhead
      ctx.fillStyle = "#4EE0A0";
      ctx.fillRect(xIn - 1.5, topY, 3, waveH);
      ctx.fillRect(xOut - 1.5, topY, 3, waveH);
      const px = padX + (this.playhead / dur) * waveW;
      ctx.fillStyle = "#FAF9F5";
      ctx.fillRect(px - 1, topY, 2, waveH);
    }

    // Bottom VU bar
    ctx.fillStyle = "#25201B";
    ctx.fillRect(0, h - 36, w, 36);
    ctx.fillStyle = "rgba(250, 249, 245, 0.12)";
    ctx.fillRect(20, h - 22, w - 40, 8);
    const vuW = Math.max(12, (w - 40) * (this.isPlaying ? this.liveLevel : 0.14));
    ctx.fillStyle = this.isPlaying ? "#4EE0A0" : "#D4842C";
    ctx.fillRect(20, h - 22, vuW, 8);
  }
}
