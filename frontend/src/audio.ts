import type { Locale } from "./api";

const localeCode: Record<Locale, string> = { en: "en-IN", kn: "kn-IN", hi: "hi-IN" };

export async function say(text: string, locale: Locale, serverVoice: boolean, speed: number, signal: AbortSignal) {
  if (signal.aborted) return false;
  if (serverVoice) {
    try {
      const response = await fetch("/api/speech/synthesize", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, locale, speed }), signal,
      });
      if (!response.ok) throw new Error("Voice is unavailable.");
      const url = URL.createObjectURL(await response.blob());
      const player = new Audio(url);
      try {
        return await new Promise<boolean>((resolve) => {
          const finish = (played: boolean) => {
            signal.removeEventListener("abort", stop);
            player.onended = null;
            player.onerror = null;
            resolve(played);
          };
          const stop = () => { player.pause(); finish(false); };
          if (signal.aborted) { finish(false); return; }
          signal.addEventListener("abort", stop, { once: true });
          player.onended = () => finish(true);
          player.onerror = () => finish(false);
          player.play().catch(() => finish(false));
        });
      } finally {
        URL.revokeObjectURL(url);
      }
    } catch {
      if (signal.aborted) return false;
    }
  }
  if (!("speechSynthesis" in window)) return false;
  const voice = window.speechSynthesis.getVoices().find((candidate) =>
    candidate.localService && candidate.lang.toLowerCase().startsWith(locale));
  if (!voice) return false;
  return new Promise<boolean>((resolve) => {
    const line = new SpeechSynthesisUtterance(text);
    line.lang = localeCode[locale];
    line.voice = voice;
    line.rate = speed / 155;
    const finish = (played: boolean) => {
      window.clearTimeout(timeout);
      signal.removeEventListener("abort", stop);
      resolve(played);
    };
    const stop = () => { window.speechSynthesis.cancel(); finish(false); };
    const timeout = window.setTimeout(stop, 35000);
    signal.addEventListener("abort", stop, { once: true });
    line.onend = () => finish(true);
    line.onerror = () => finish(false);
    window.speechSynthesis.speak(line);
  });
}

export interface Capture {
  stop: (keep: boolean) => void;
  result: Promise<Blob | null>;
}

export async function microphone(level: (value: number) => void): Promise<Capture> {
  if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
    throw new Error("The microphone needs a supported browser and localhost or HTTPS.");
  }
  let stream: MediaStream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "NotAllowedError") {
      throw new Error("Microphone permission was denied. Allow it in your browser settings or try the guided demo.");
    }
    throw new Error("No microphone is available. Connect one or try a recorded clip.");
  }
  let context: AudioContext | undefined;
  let frame = 0;
  const mime = ["audio/webm;codecs=opus", "audio/mp4", "audio/ogg;codecs=opus", "audio/webm"]
    .find((type) => MediaRecorder.isTypeSupported(type));
  let recorder: MediaRecorder;
  try {
    recorder = new MediaRecorder(stream, mime ? { mimeType: mime } : undefined);
    context = new AudioContext();
    await context.resume();
  } catch {
    stream.getTracks().forEach((track) => track.stop());
    void context?.close();
    throw new Error("This browser could not open the audio recorder.");
  }
  const analyser = context.createAnalyser();
  analyser.fftSize = 512;
  context.createMediaStreamSource(stream).connect(analyser);
  const samples = new Float32Array(analyser.fftSize);
  const chunks: Blob[] = [];
  let keep = true;
  let stopped = false;
  let lastSpeech = 0;
  const started = performance.now();
  const stop = (save: boolean) => {
    if (stopped) return;
    stopped = true;
    keep = save;
    cancelAnimationFrame(frame);
    if (recorder.state !== "inactive") recorder.stop();
    stream.getTracks().forEach((track) => track.stop());
    void context?.close();
    level(0);
  };
  const result = new Promise<Blob | null>((resolve) => {
    recorder.ondataavailable = (event) => { if (event.data.size) chunks.push(event.data); };
    recorder.onstop = () => resolve(keep ? new Blob(chunks, { type: recorder.mimeType }) : null);
    recorder.onerror = () => { stop(false); resolve(null); };
    recorder.start();
  });
  const draw = (now: number) => {
    analyser.getFloatTimeDomainData(samples);
    const rms = Math.sqrt(samples.reduce((total, n) => total + n * n, 0) / samples.length);
    level(Math.min(1, rms * 8));
    if (rms > 0.013) lastSpeech = now;
    if (now - started > 15000 || (lastSpeech && now - lastSpeech > 1500)) stop(true);
    else if (!stopped) frame = requestAnimationFrame(draw);
  };
  frame = requestAnimationFrame(draw);
  return { stop, result };
}

