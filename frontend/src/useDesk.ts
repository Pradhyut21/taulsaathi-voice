import { useEffect, useRef, useState } from "react";
import { api, txPath, write } from "./api";
import type { Capabilities, Locale, Mode, Scenario, Transaction } from "./api";
import { microphone, say } from "./audio";
import type { Capture } from "./audio";

type Phase = "ready" | "starting" | "recording" | "processing" | "speaking";

function storedLocale(): Locale {
  const value = localStorage.getItem("taulsaathi-locale");
  return value === "kn" || value === "hi" ? value : "en";
}

export function useDesk() {
  const [tx, setTransaction] = useState<Transaction | null>(null);
  const [locale, setLocale] = useState<Locale>(storedLocale);
  const [mode, setMode] = useState<Mode>("live");
  const [caps, setCaps] = useState<Capabilities | null>(null);
  const [phase, setPhase] = useState<Phase>("ready");
  const [level, setLevel] = useState(0);
  const [error, setError] = useState("");
  const [soundIssue, setSoundIssue] = useState(false);
  const [scenario, setScenario] = useState<Scenario | null>(null);
  const [step, setStep] = useState(0);
  const [speed, setSpeed] = useState(() => {
    const value = Number(localStorage.getItem("taulsaathi-speed") ?? "155");
    return Number.isFinite(value) && value >= 95 && value <= 220 ? value : 155;
  });
  const capture = useRef<Capture | null>(null);
  const playing = useRef<AbortController | null>(null);
  const locked = useRef(false);

  useEffect(() => {
    let active = true;
    async function update() {
      try {
        const result = await api<Capabilities>("/capabilities");
        if (active) setCaps(result);
      } catch { if (active) setCaps(null); }
    }
    void update();
    const timer = window.setInterval(update, 3500);
    return () => {
      active = false;
      window.clearInterval(timer);
      playing.current?.abort();
      capture.current?.stop(false);
    };
  }, []);

  const busy = phase !== "ready";
  const terminal = tx?.state === "CONFIRMED" || tx?.state === "CANCELLED";

  function adopt(item: Transaction) {
    setTransaction((current) => item.transcript === null && current?.id === item.id
      ? { ...item, transcript: current.transcript }
      : item);
  }

  async function job(task: () => Promise<void>) {
    if (locked.current) return;
    locked.current = true;
    setError("");
    try { await task(); }
    catch (reason) { setError(reason instanceof Error ? reason.message : "Something went wrong. Please try again."); }
    finally {
      setPhase("ready");
      locked.current = false;
    }
  }

  async function create(chosenMode: Mode, chosenLocale: Locale, replacesId?: string) {
    const result = await api<Transaction>("/transactions", write("POST", { mode: chosenMode, locale: chosenLocale, replaces_id: replacesId }));
    adopt(result);
    return result;
  }

  async function acknowledge(item: Transaction) {
    if (!item.review_token || item.state !== "REVIEWING") return;
    adopt(await api<Transaction>(txPath(item.id, "/review"), write("POST", { revision: item.revision, token: item.review_token })));
    setSoundIssue(false);
  }

  async function speak(item: Transaction, shouldAcknowledge = true) {
    playing.current?.abort();
    const controller = new AbortController();
    playing.current = controller;
    setPhase("speaking");
    setSoundIssue(false);
    const played = await say(item.prompt, item.locale, caps?.tts.status === "ready", speed, controller.signal);
    if (controller.signal.aborted) return;
    if (played && shouldAcknowledge) await acknowledge(item);
    if (!played && item.state === "REVIEWING") setSoundIssue(true);
  }

  async function restart(chosenMode = "live" as Mode, chosenLocale = locale, chosenScenario: Scenario | null = null, replacesId?: string) {
    await job(async () => {
      if (tx && !terminal) await api<Transaction>(txPath(tx.id, "/cancel"), write("POST"));
      setMode(chosenMode);
      setLocale(chosenLocale);
      localStorage.setItem("taulsaathi-locale", chosenLocale);
      setScenario(chosenScenario);
      setStep(0);
      setSoundIssue(false);
      setTransaction(null);
      if (replacesId) await create(chosenMode, chosenLocale, replacesId);
    });
  }

  async function upload(item: Transaction, source: Blob, turn: string) {
    setPhase("processing");
    const body = new FormData();
    body.set("clip", source, "turn");
    body.set("revision", String(item.revision));
    body.set("turn_token", turn);
    let result: Transaction;
    try {
      result = await api<Transaction>(txPath(item.id, "/audio"), { method: "POST", body });
    } catch (error) {
      await api<Transaction>(txPath(item.id, "/turn/abort"), write("POST", { revision: item.revision, token: turn })).catch(() => undefined);
      await api<Transaction>(txPath(item.id)).then(adopt).catch(() => undefined);
      throw error;
    }
    adopt(result);
    await speak(result);
  }

  function record() {
    if (capture.current) {
      capture.current.stop(true);
      return;
    }
    void job(async () => {
      setPhase("starting");
      if (caps?.stt.status !== "ready") throw new Error("Local speech is unavailable. Open Settings or use the guided demo.");
      const item = tx ?? await create("live", locale);
      const recording = await microphone(setLevel);
      capture.current = recording;
      let token: string | undefined;
      try {
        const opened = await api<{turn: string}>(txPath(item.id, "/turn"), write("POST", { revision: item.revision }));
        token = opened.turn;
        setPhase("recording");
        const clip = await recording.result;
        if (!clip?.size) {
          adopt(await api<Transaction>(txPath(item.id, "/turn/abort"), write("POST", { revision: item.revision, token })));
          return;
        }
        capture.current = null;
        await upload(item, clip, token);
      } finally {
        recording.stop(false);
        capture.current = null;
      }
    });
  }

  function recorded(file: File) {
    void job(async () => {
      if (caps?.stt.status !== "ready") throw new Error("The local speech model is unavailable. Check Settings.");
      setPhase("processing");
      const item = tx ?? await create("recorded", locale);
      const { turn } = await api<{turn: string}>(txPath(item.id, "/turn"), write("POST", { revision: item.revision }));
      await upload(item, file, turn);
    });
  }

  function textTurn(text: string, sample = false) {
    void job(async () => {
      setPhase("processing");
      const item = tx ?? await create(mode, locale);
      const result = await api<Transaction>(txPath(item.id, "/utterance"), write("POST", { text, revision: item.revision }));
      adopt(result);
      if (sample) setStep((previous) => previous + 1);
      if (!sample) await speak(result);
    });
  }

  function replay() {
    void job(async () => {
      if (!tx) {
        await speak(await create(mode, locale), false);
        return;
      }
      const review = tx.state === "AWAITING_CONFIRMATION" || tx.state === "REVIEWING";
      const result = review ? await api<Transaction>(txPath(tx.id, "/replay"), write("POST")) : tx;
      if (review) adopt(result);
      await speak(result);
    });
  }

  function confirm() {
    if (!tx) return;
    void job(async () => {
      const result = await api<Transaction>(txPath(tx.id, "/confirm"), write("POST", { revision: tx.revision }));
      adopt(result);
      await speak(result, false);
    });
  }

  function cancel() {
    if (!tx) return;
    void job(async () => {
      const result = await api<Transaction>(txPath(tx.id, "/cancel"), write("POST"));
      adopt(result);
      await speak(result, false);
    });
  }

  function reviewVisually() { if (tx) void job(() => acknowledge(tx)); }
  function speechSpeed(next: number) { setSpeed(next); localStorage.setItem("taulsaathi-speed", String(next)); }
  function clearLocalDraft() { setTransaction(null); setSoundIssue(false); setStep(0); }

  return { tx, locale, mode, caps, phase, level, error, soundIssue, scenario, step, speed, busy, terminal,
    restart, record, recorded, textTurn, replay, confirm, cancel, reviewVisually, speechSpeed, clearLocalDraft,
    stopPlayback: () => playing.current?.abort() };
}

