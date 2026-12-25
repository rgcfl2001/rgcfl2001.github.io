/**
 * Home Studio — Local iPhone Recording (.m4a AAC/ALAC, .caf, .mov, .mp4, .aac) to WAV Converter
 * Powered by official MIT-licensed FFmpeg.wasm (18k+ stars, built on 70k+ star FFmpeg).
 * Streams ffmpeg-core.wasm from same-origin vendor/ffmpeg/ with live progress,
 * runs inside a dedicated Web Worker (with automatic direct-core fallback),
 * 100% local in browser — zero server upload, zero external CDN dependencies.
 */

let engineState = null; // { mode: "worker", worker } | { mode: "direct", ff }
let initPromise = null;
let msgSeq = 1;

async function fetchWasmWithProgress(onStage) {
  const wasmUrl = new URL("../vendor/ffmpeg/ffmpeg-core.wasm", import.meta.url).href;
  const res = await fetch(wasmUrl);
  if (!res.ok) {
    throw new Error(`無法載入 FFmpeg 引擎 (${res.status})`);
  }

  const total = Number(res.headers.get("content-length")) || 32232419;
  if (!res.body || !res.body.getReader) {
    if (onStage) onStage("首次載入 FFmpeg 本地轉檔引擎中…", 28);
    return await res.arrayBuffer();
  }

  const reader = res.body.getReader();
  const chunks = [];
  let received = 0;
  let lastReport = 0;

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    chunks.push(value);
    received += value.byteLength;
    const now = performance.now();
    if (onStage && (now - lastReport > 90 || received >= total)) {
      lastReport = now;
      const frac = Math.min(1, received / total);
      const mbDone = (received / (1024 * 1024)).toFixed(1);
      const mbTot = (total / (1024 * 1024)).toFixed(1);
      onStage(`首次載入 FFmpeg 本地引擎（${mbDone} / ${mbTot} MB）…`, 8 + Math.round(frac * 36));
    }
  }

  const merged = new Uint8Array(received);
  let offset = 0;
  for (const c of chunks) {
    merged.set(c, offset);
    offset += c.byteLength;
  }
  return merged.buffer;
}

function callWorker(worker, type, payload, transfer = [], onProgress = null) {
  return new Promise((resolve, reject) => {
    const id = msgSeq++;
    const onMessage = (e) => {
      const msg = e.data || {};
      if (msg.type === "progress" && onProgress && msg.data && Number.isFinite(msg.data.progress)) {
        onProgress(Math.max(0, Math.min(100, Math.round(msg.data.progress * 100))));
        return;
      }
      if (msg.id !== id) return;
      cleanup();
      if (msg.ok) resolve(msg);
      else reject(new Error(msg.error || "FFmpeg worker error"));
    };
    const onError = (err) => {
      cleanup();
      reject(new Error(err?.message || "FFmpeg worker failed to load"));
    };
    const cleanup = () => {
      worker.removeEventListener("message", onMessage);
      worker.removeEventListener("error", onError);
      worker.removeEventListener("messageerror", onError);
    };
    worker.addEventListener("message", onMessage);
    worker.addEventListener("error", onError);
    worker.addEventListener("messageerror", onError);
    worker.postMessage({ id, type, payload }, transfer);
  });
}

async function ensureEngine(onStage) {
  if (engineState) return engineState;
  if (initPromise) return initPromise;

  initPromise = (async () => {
    const wasmBuffer = await fetchWasmWithProgress(onStage);
    if (onStage) onStage("正在啟動 FFmpeg.wasm 本地轉檔核心…", 48);

    // Prefer dedicated Web Worker so UI stays silky smooth during long recordings
    try {
      const workerUrl = new URL("./ffmpeg-worker.js?v=20261225r21", import.meta.url);
      const worker = new Worker(workerUrl, { type: "module" });
      const wasmCopy = wasmBuffer.slice(0);
      await callWorker(worker, "init", { wasmBuffer: wasmCopy }, [wasmCopy]);
      engineState = { mode: "worker", worker };
      return engineState;
    } catch (workerErr) {
      console.warn("Module Worker unavailable, falling back to direct FFmpeg core:", workerErr);
      const mod = await import("../vendor/ffmpeg/ffmpeg-core.js");
      const createFFmpegCore = mod.default;
      const ff = await createFFmpegCore({ wasmBinary: new Uint8Array(wasmBuffer) });
      engineState = { mode: "direct", ff };
      return engineState;
    }
  })().catch((err) => {
    initPromise = null;
    throw err;
  });

  return initPromise;
}

function getSafeExt(filename) {
  const m = (filename || "").toLowerCase().match(/\.([a-z0-9]{2,5})$/);
  return m ? m[1] : "m4a";
}

function makeWavFileName(filename) {
  const base = (filename || "iPhone_Recording").replace(/\.[^.]+$/, "");
  return `${base}.wav`;
}

/**
 * Convert any Apple iPhone Voice Memo (.m4a AAC or Apple Lossless ALAC, .caf, .mov, .mp4, etc.)
 * into a clean 44.1kHz 16-bit Stereo PCM WAV file completely locally in the browser.
 */
export async function convertToEditableWav(file, { onStage, onProgress } = {}) {
  const engine = await ensureEngine(onStage);
  const ext = getSafeExt(file.name);
  const stamp = Date.now().toString(36);
  const inName = `in_${stamp}.${ext}`;
  const outName = `out_${stamp}.wav`;

  if (onStage) onStage(`FFmpeg.wasm 正在轉換「${file.name}」成無損 WAV…`, 56);
  const inputBuffer = await file.arrayBuffer();

  let wavArrayBuffer;
  if (engine.mode === "worker") {
    const res = await callWorker(
      engine.worker,
      "convert",
      { inName, outName, inputBuffer },
      [inputBuffer],
      onProgress
    );
    wavArrayBuffer = res.wavBuffer;
  } else {
    const ff = engine.ff;
    ff.setProgress((data) => {
      if (onProgress && data && Number.isFinite(data.progress)) {
        onProgress(Math.max(0, Math.min(100, Math.round(data.progress * 100))));
      }
    });
    ff.FS.writeFile(inName, new Uint8Array(inputBuffer));
    try {
      const exitCode = ff.exec(
        "-y",
        "-i", inName,
        "-vn",
        "-acodec", "pcm_s16le",
        "-ar", "44100",
        "-ac", "2",
        outName
      );
      ff.reset();
      if (exitCode !== 0) throw new Error(`FFmpeg exited with status ${exitCode}`);
      const outBytes = ff.FS.readFile(outName);
      wavArrayBuffer = outBytes.buffer.slice(outBytes.byteOffset, outBytes.byteOffset + outBytes.byteLength);
    } finally {
      try { ff.FS.unlink(inName); } catch (_) {}
      try { ff.FS.unlink(outName); } catch (_) {}
    }
  }

  return {
    wavBlob: new Blob([wavArrayBuffer], { type: "audio/wav" }),
    wavArrayBuffer,
    wavFileName: makeWavFileName(file.name)
  };
}
