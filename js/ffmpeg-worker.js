/**
 * Home Studio — Dedicated Module Web Worker for FFmpeg.wasm Core
 * Loads official MIT-licensed ffmpeg-core.js directly from same-origin vendor/ffmpeg/
 * using pre-fetched wasmBinary (zero external CDN calls, zero importScripts hacks).
 */

import createFFmpegCore from "../vendor/ffmpeg/ffmpeg-core.js";

let ff = null;

self.onmessage = async (event) => {
  const { id, type, payload } = event.data || {};
  try {
    if (type === "init") {
      if (!ff) {
        const wasmBinary = new Uint8Array(payload.wasmBuffer);
        ff = await createFFmpegCore({ wasmBinary });
        ff.setProgress((data) => {
          self.postMessage({ type: "progress", data });
        });
      }
      self.postMessage({ id, ok: true });
      return;
    }

    if (type === "convert") {
      if (!ff) throw new Error("FFmpeg core not initialized");
      const { inName, outName, inputBuffer } = payload;
      const inputBytes = new Uint8Array(inputBuffer);
      ff.FS.writeFile(inName, inputBytes);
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
        if (exitCode !== 0) {
          throw new Error(`FFmpeg exited with status ${exitCode}`);
        }
        const outBytes = ff.FS.readFile(outName);
        const wavCopy = outBytes.buffer.slice(outBytes.byteOffset, outBytes.byteOffset + outBytes.byteLength);
        self.postMessage({ id, ok: true, wavBuffer: wavCopy }, [wavCopy]);
      } finally {
        try { ff.FS.unlink(inName); } catch (_) {}
        try { ff.FS.unlink(outName); } catch (_) {}
      }
      return;
    }

    throw new Error(`Unknown worker message: ${type}`);
  } catch (err) {
    self.postMessage({ id, ok: false, error: err?.message || String(err) });
  }
};
