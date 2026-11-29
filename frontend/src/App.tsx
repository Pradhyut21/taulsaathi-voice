import { useEffect, useState } from "react";
import type { FormEvent, ReactNode } from "react";
import {
  AudioLines, BadgeCheck, Box, ChartNoAxesColumnIncreasing, Check, ChevronDown, CircleAlert,
  CircleHelp, Clock3, Download, FileCheck2, FileText, FlaskConical, Globe2, IndianRupee, Keyboard,
  LockKeyhole, Mic, PackageOpen, Play, Plus, RotateCcw, Scale, Settings2, Share2, ShieldCheck,
  Square, Volume2, Weight, X,
} from "lucide-react";
import { api, txPath, write } from "./api";
import type { Capabilities, Locale, Receipt, Scenario, Summary, Transaction } from "./api";
import { amount, fields, kg, label, languages, MATERIALS, time, transactionState } from "./format";
import { Mark } from "./icons";
import { useDesk } from "./useDesk";

type View = "transact" | "history" | "today" | "demo" | "settings" | "receipt";
const NAV = [
  { view: "transact", name: "New transaction", icon: Mic },
  { view: "history", name: "Receipt history", icon: FileText },
  { view: "today", name: "Today’s summary", icon: ChartNoAxesColumnIncreasing },
  { view: "demo", name: "Guided demo", icon: FlaskConical },
  { view: "settings", name: "Settings", icon: Settings2 },
] as const;
const PHASE_TEXT = {
  ready: "", starting: "Opening microphone…", recording: "Listening…",
  processing: "Checking your words…", speaking: "Reading back…",
};
const EXAMPLES: Record<Locale, string> = {
  en: "Paper, 25 kilos, container 2 kilos, rate 20 rupees.",
  kn: "Paper ಇಪ್ಪತ್ತೈದು kilo, ಡಬ್ಬಾ ಎರಡು kilo, rate ಇಪ್ಪತ್ತು ರೂಪಾಯಿ.",
  hi: "Plastic पंद्रह किलो, डब्बा एक किलो, rate तीस रुपये.",
};
const GREETING: Record<Locale, string> = {
  en: "Tell me the material, total weight, container weight and rate.",
  kn: "ವಸ್ತು, ಒಟ್ಟು ತೂಕ, ಡಬ್ಬಾದ ತೂಕ ಮತ್ತು ದರ ಹೇಳಿ.",
  hi: "सामान, कुल वज़न, डब्बे का वज़न और भाव बताइए।",
};

function ErrorLine({ message }: { message?: string }) {
  return message ? <div className="warning" role="alert"><CircleAlert size={18} /><span>{message}</span></div> : null;
}

function Loading({ children = "Loading…" }: { children?: ReactNode }) {
  return <div className="blank" role="status">{children}</div>;
}

function pathState() {
  const [page, id] = window.location.hash.slice(1).split("/");
  const view: View = NAV.some((nav) => nav.view === page) ? page as View : page === "receipt" && id ? page : "transact";
  return { view, id: id ?? "" };
}

function readiness(caps: Capabilities | null) {
  if (caps?.stt.status === "ready") return "Local voice ready";
  if (caps?.stt.status === "downloading") return "Downloading voice model…";
  if (caps?.stt.status === "loading") return "Loading voice model";
  if (caps?.stt.status === "error") return "Voice service needs attention";
  if (!caps) return "Checking voice";
  return "Voice model unavailable";
}

function Header({ title, subtitle, after }: { title: string; subtitle: string; after?: ReactNode }) {
  return <header className="page-header">
    <div><h1>{title}</h1><p>{subtitle}</p></div>{after}
  </header>;
}

function SummaryCard({ title, value, icon }: { title: string; value: string | number; icon: ReactNode }) {
  return <div className="metric card"><span className="metric-icon">{icon}</span><p>{title}</p><strong>{value}</strong></div>;
}

function Values({ tx }: { tx: Transaction | null }) {
  const order = [
    ["material", PackageOpen], ["gross", Scale], ["tare", Box], ["net", Weight], ["rate", IndianRupee],
  ] as const;
  return <dl className="values">
    {order.map(([key, Icon]) => {
      const issue = key !== "net" && tx?.issues[key];
      return <div key={key}>
        <dt><span className="field-icon"><Icon size={17} /></span>{fields[key]}</dt>
        <dd className={issue ? "field-warning" : undefined}>
          {issue ? (issue === "missing" ? "Missing" : "Check") : label(key, tx)}
        </dd>
      </div>;
    })}
  </dl>;
}

function RecordControls({ desk }: { desk: ReturnType<typeof useDesk> }) {
  const [text, setText] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [fileUrl, setFileUrl] = useState("");
  const [samples, setSamples] = useState<Array<{ id: string; locale: Locale; label: string }>>([]);
  const [sampleError, setSampleError] = useState("");
  useEffect(() => {
    if (desk.mode !== "recorded") return;
    api<typeof samples>("/speech/samples").then(setSamples).catch(() => setSamples([]));
  }, [desk.mode]);
  useEffect(() => {
    if (!file) { setFileUrl(""); return; }
    const url = URL.createObjectURL(file);
    setFileUrl(url);
    return () => URL.revokeObjectURL(url);
  }, [file]);
  const recording = desk.phase === "recording";
  const sample = desk.scenario?.turns[desk.step];
  const localSamples = samples.filter((item) => item.locale === desk.locale);
  async function chooseSample(id: string) {
    if (!id) return;
    setSampleError("");
    try {
      const response = await fetch("/api/speech/samples/" + encodeURIComponent(id));
      if (!response.ok) throw new Error("The audio sample is unavailable.");
      setFile(new File([await response.blob()], id + ".wav", { type: "audio/wav" }));
    } catch (reason) { setSampleError((reason as Error).message); }
  }
  const phase = PHASE_TEXT[desk.phase];
  const headline = desk.mode === "demo" ? "Try a sample transaction" : desk.mode === "manual"
    ? "Enter transaction details" : desk.mode === "recorded" ? "Transcribe a recording" : "Speak your transaction";
  return <div className={"voice-stage mode-" + desk.mode}>
    <div className="stage-heading">
      <h2>{headline}</h2>
      <p>{desk.mode === "demo" ? desk.scenario?.name : desk.mode === "manual"
        ? "Enter the material, weights and rate in one line."
        : desk.mode === "recorded" ? "Upload a short recording and check what the local model heard."
          : desk.terminal ? transactionState(desk.tx) : "Say the material, gross weight, container weight and rate."}</p>
    </div>
    {desk.mode === "live" && <div className="mic-area">
      <span className="mic-orbit orbit-two" aria-hidden="true" />
      <span className="mic-orbit orbit-one" aria-hidden="true" />
      <button type="button" className={"mic-button " + (recording ? "recording" : "")}
        aria-label={recording ? "Stop recording" : "Start recording"} onClick={desk.record}
        disabled={(desk.busy && !recording) || desk.terminal}>
        {recording ? <Square size={29} fill="currentColor" /> : <Mic size={34} strokeWidth={2} />}
      </button>
      <div className="mic-caption" role="status">
        {phase || (desk.terminal ? "Transaction ended" : "Tap to speak")}
      </div>
      {recording && <progress className="audio-level" aria-label="Microphone level" value={desk.level} max={1} />}
    </div>}
    {desk.mode === "recorded" && <div className="mode-content">
      <label className="file-label"><input type="file" accept="audio/*,video/webm" onChange={(event) => setFile(event.target.files?.[0] ?? null)} disabled={desk.busy || desk.terminal} />
        <span>{file ? file.name : "Choose an audio file"}</span></label>
      {localSamples.length > 0 && <select aria-label="Synthetic audio samples" value="" disabled={desk.busy || desk.terminal}
        onChange={(event) => void chooseSample(event.target.value)}>
        <option value="">Load a synthetic sample</option>
        {localSamples.map((item) => <option key={item.id} value={item.id}>{item.label}</option>)}
      </select>}
      <ErrorLine message={sampleError} />
      {fileUrl && <audio aria-label="Play selected recording" src={fileUrl} controls />}
      <button className="button stage-action" disabled={!file || desk.busy || desk.terminal} onClick={() => { if (file) desk.recorded(file); }}>
        <AudioLines size={18} /> {phase || "Transcribe clip"}
      </button>
    </div>}
    {desk.mode === "manual" && <form className="mode-content" onSubmit={(event: FormEvent) => {
      event.preventDefault();
      if (text.trim()) { desk.textTurn(text.trim()); setText(""); }
    }}>
      <label htmlFor="manual-text">Transaction or correction</label>
      <input id="manual-text" placeholder="Paper 25 kg, container 2 kg, rate 20" value={text}
        onChange={(event) => setText(event.target.value)} disabled={desk.busy || desk.terminal} maxLength={600} />
      <button className="button stage-action" disabled={!text.trim() || desk.busy || desk.terminal}>{phase || "Check details"}</button>
    </form>}
    {desk.mode === "demo" && <div className="mode-content">
      <div className="sample-turn" lang={desk.locale}>{sample ?? "Scenario complete."}</div>
      {desk.tx?.state === "REVIEWING" ? <button className="button stage-action" disabled={desk.busy} onClick={desk.reviewVisually}>
        <Check size={17} /> Review values and continue
      </button> : <button className="button stage-action" disabled={desk.busy || !sample || desk.terminal}
        onClick={() => { if (sample) desk.textTurn(sample, true); }}><Play size={17} /> {phase || "Send sample turn"}</button>}
      <div className="sample-target">Expected result <strong>{desk.scenario?.expected}</strong></div>
    </div>}
    {desk.phase === "speaking" && <button className="stop-playing" onClick={desk.stopPlayback}>Stop playback</button>}
  </div>;
}

function DeskView({ desk, go, launch }: {
  desk: ReturnType<typeof useDesk>; go: (view: View, id?: string) => void;
  launch: (mode: "live" | "recorded" | "manual") => void;
}) {
  const state = transactionState(desk.tx);
  const finished = desk.tx?.state === "CONFIRMED";
  return <>
    <Header title="New transaction" subtitle="Speak the deal and review every number before you confirm."
      after={<label className="language-picker">
        <Globe2 size={18} /><span className="sr-only">Transaction language</span>
        <select aria-label="Transaction language" value={desk.locale} disabled={desk.busy || desk.mode === "demo"}
          onChange={(event) => void desk.restart(desk.mode, event.target.value as Locale)}>
          {Object.entries(languages).map(([key, value]) => <option key={key} value={key}>{value}</option>)}
        </select><ChevronDown size={15} />
      </label>} />
    <div className="mode-bar">
      <div className="mode-tabs" aria-label="Input mode">
        <button className={desk.mode === "live" ? "selected" : ""} onClick={() => launch("live")} disabled={desk.busy}><Mic size={16} /> Live voice</button>
        <button className={desk.mode === "recorded" ? "selected" : ""} onClick={() => launch("recorded")} disabled={desk.busy}><AudioLines size={16} /> Recorded audio</button>
        <button className={desk.mode === "manual" ? "selected" : ""} onClick={() => launch("manual")} disabled={desk.busy}><Keyboard size={16} /> Manual input</button>
      </div>
      <span className={"provider " + (desk.caps?.stt.status === "ready" ? "online" : "")}><span className="provider-dot" />{readiness(desk.caps)}</span>
    </div>
    {desk.mode === "demo" && <div className="warning demo-warning"><FlaskConical size={18} /> Simulated demo — sample transcript input.</div>}
    {desk.mode === "manual" && <div className="warning demo-warning"><Keyboard size={18} /> Manual input — typed details.</div>}
    <ErrorLine message={desk.error} />
    <div className="desk-grid">
      <div className="desk-main">
        <RecordControls desk={desk} key={desk.locale + desk.mode + (desk.scenario?.id ?? "")} />
        <section className="card readback-card" aria-labelledby="assistant-label">
          <div className="section-line">
            <span className="field-icon speaker-icon"><Volume2 size={18} /></span>
            <h2 id="assistant-label">Assistant readback</h2>
            <button className="icon-button" title="Replay readback" aria-label="Replay readback" onClick={desk.replay} disabled={desk.busy}><RotateCcw size={17} /></button>
          </div>
          <p aria-live="polite" lang={desk.tx?.locale ?? desk.locale}>{desk.tx?.prompt ?? GREETING[desk.locale]}</p>
          {desk.tx?.transcript && <div className="transcript"><span>Transcript</span><p lang={desk.tx.locale}>{desk.tx.transcript}</p></div>}
          {desk.soundIssue && desk.mode === "live" && <ErrorLine message="Audio could not play. Try Replay to hear the latest values." />}
          {desk.soundIssue && desk.mode !== "demo" && <button className="button secondary" disabled={desk.busy} onClick={desk.reviewVisually}>I reviewed these values on screen</button>}
          {desk.tx?.agreement.verifier === "unavailable" && <small className="single-engine">Single recognizer for this reply</small>}
        </section>
      </div>
      <section className="card transaction-card" aria-labelledby="details-label">
        <div className="transaction-title"><h2 id="details-label">Transaction details</h2>
          <span className={"state " + (finished ? "good" : state === "Needs clarification" ? "needs" : "")}>{state}</span></div>
        <Values tx={desk.tx} />
        <div className="total-panel"><div><span>Total payable</span>{desk.tx?.revision ? <small>Revision {desk.tx.revision}</small> : null}</div>
          <strong>{amount(desk.tx?.calculation.total_paise)}</strong></div>
        {finished && desk.tx ? <button className="button solid wide" disabled={desk.busy} onClick={() => go("receipt", desk.tx?.id)}><FileCheck2 size={18} /> View receipt</button>
          : <button className="button solid wide" onClick={desk.confirm}
              disabled={desk.tx?.state !== "AWAITING_CONFIRMATION" || desk.busy || desk.mode === "demo"}><Check size={18} /> Confirm transaction</button>}
        {desk.terminal
          ? <button className="button plain wide" disabled={desk.busy} onClick={() => launch("live")}><Plus size={17} /> Start again</button>
          : <button className="button plain wide" onClick={desk.cancel} disabled={!desk.tx || desk.busy}><X size={17} /> Cancel draft</button>}
      </section>
    </div>
    <aside className="example">
      <span className="example-icon"><CircleHelp size={19} /></span>
      <div><strong>Try saying</strong><p lang={desk.locale}>“{EXAMPLES[desk.locale]}”</p></div>
      <button className="button secondary" onClick={() => go("demo")}><FlaskConical size={17} /> Guided demo</button>
    </aside>
  </>;
}

function HistoryView({ go }: { go: (view: View, id?: string) => void }) {
  const [demo, setDemo] = useState(false);
  const [query, setQuery] = useState("");
  const [material, setMaterial] = useState("");
  const [day, setDay] = useState("");
  const [rows, setRows] = useState<Transaction[] | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    setRows(null); setError("");
    const search = new URLSearchParams({ demo: String(demo), query, material, day });
    api<Transaction[]>("/transactions?" + search, { signal: controller.signal }).then(setRows)
      .catch((reason: Error) => { if (!controller.signal.aborted) setError(reason.message); });
    return () => controller.abort();
  }, [demo, query, material, day]);
  return <>
    <Header title="Receipt history" subtitle="Find confirmed transactions and export your local records."
      after={<a className="button secondary" href="/api/export/csv" download><Download size={17} /> Export CSV</a>} />
    <section className="card history">
      <div className="filters">
        <label>Receipt ID<input type="search" placeholder="Search by receipt ID" value={query} onChange={(event) => setQuery(event.target.value)} /></label>
        <label>Material<select value={material} onChange={(event) => setMaterial(event.target.value)}><option value="">All materials</option>
          {MATERIALS.map((value) => <option key={value} value={value}>{value}</option>)}</select></label>
        <label>Date<input type="date" value={day} onChange={(event) => setDay(event.target.value)} /></label>
        <label className="check-label"><input type="checkbox" checked={demo} onChange={(event) => setDemo(event.target.checked)} /> Demo receipts</label>
      </div>
      <ErrorLine message={error} />
      {!rows && !error && <Loading />}
      {rows?.length === 0 && <div className="blank"><FileText size={29} /><strong>No receipts found</strong><span>Confirmed transactions appear here.</span></div>}
      {rows && rows.length > 0 && <div className="table-wrap"><table><thead><tr><th>Receipt</th><th>Material</th><th>Net weight</th><th>Total</th><th>Date (IST)</th></tr></thead>
        <tbody>{rows.map((tx) => <tr key={tx.id}><td><button className="text-button" onClick={() => go("receipt", tx.id)}>{tx.id.slice(0, 9)}</button>{tx.replacement_id && " · Replaced"}</td>
          <td className="capitalize">{tx.values.material}</td><td>{kg(tx.calculation.net_g)}</td>
          <td>{amount(tx.calculation.total_paise)}</td><td>{time(tx.confirmed_at)}</td></tr>)}</tbody></table></div>}
    </section>
  </>;
}

function TodayView() {
  const [data, setData] = useState<Summary | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { api<Summary>("/summary").then(setData).catch((reason: Error) => setError(reason.message)); }, []);
  return <>
    <Header title="Today’s summary" subtitle={data ? "Confirmed transactions for " + data.day + " (IST)." : "Review today’s confirmed transactions."} />
    <ErrorLine message={error} />
    {!data && !error && <Loading />}
    {data && <>
      <div className="metric-grid">
        <SummaryCard title="Confirmed receipts" value={data.count} icon={<BadgeCheck />} />
        <SummaryCard title="Net weight" value={kg(data.net_g)} icon={<Scale />} />
        <SummaryCard title="Total payable" value={amount(data.total_paise)} icon={<IndianRupee />} />
        <SummaryCard title="Revised drafts" value={data.corrected} icon={<RotateCcw />} />
      </div>
      <section className="card list-card"><h2>Material breakdown</h2>
        {data.materials.length === 0 ? <div className="blank">No confirmed transactions today.</div>
          : <ul className="detail-list">{data.materials.map((row) => <li key={row.material}><span className="capitalize">{row.material}</span><strong>{kg(row.net_g)} · {row.count}</strong></li>)}</ul>}
      </section>
    </>}
  </>;
}

function DemoView({ choose }: { choose: (scenario: Scenario) => void }) {
  const [scenarios, setScenarios] = useState<Scenario[] | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { api<Scenario[]>("/demo/scenarios").then(setScenarios).catch((reason: Error) => setError(reason.message)); }, []);
  return <>
    <Header title="Guided demo" subtitle="Walk through sample transactions without a microphone." />
    <div className="warning demo-warning"><FlaskConical size={18} /> Simulated demo — sample transcript input.</div>
    <ErrorLine message={error} />
    {!scenarios && !error && <Loading />}
    <div className="demo-grid">{scenarios?.map((scenario) => <article className="card demo-card" key={scenario.id}>
      <h2>{scenario.name}</h2><p>{scenario.description}</p>
      <div><strong>{scenario.expected}</strong><button className="button secondary" onClick={() => choose(scenario)}><Play size={15} /> Try scenario</button></div>
    </article>)}</div>
  </>;
}

function SettingsView({ desk }: { desk: ReturnType<typeof useDesk> }) {
  const [keep, setKeep] = useState<boolean | null>(null);
  const [pending, setPending] = useState(false);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  useEffect(() => { api<{transcripts: boolean}>("/settings").then((body) => setKeep(body.transcripts))
    .catch((reason: Error) => setError(reason.message)); }, []);
  async function setting(transcripts: boolean) {
    setPending(true); setError(""); setNotice("");
    try { const result = await api<{transcripts: boolean}>("/settings", write("PUT", { transcripts })); setKeep(result.transcripts); }
    catch (reason) { setError((reason as Error).message); }
    finally { setPending(false); }
  }
  async function erase() {
    if (!window.confirm("Delete all local transactions and receipts?")) return;
    setPending(true); setError(""); setNotice("");
    try {
      await api("/history", write("DELETE"));
      desk.clearLocalDraft();
      setNotice("Local transactions and receipts deleted.");
    }
    catch (reason) { setError((reason as Error).message); }
    finally { setPending(false); }
  }
  return <>
    <Header title="Settings" subtitle="Manage speech, language and local storage." />
    <ErrorLine message={error} />
    <div className="settings-grid">
      <section className="card list-card">
        <h2>Voice providers</h2><ul className="detail-list">
          <li><span>Recognition</span><strong>{readiness(desk.caps)}</strong></li>
          <li><span>Model</span><strong>{desk.caps?.stt.model ?? "—"} · CPU</strong></li>
          <li><span>Number verifier</span><strong>{desk.caps?.verifier.languages[desk.locale] ?? "—"}</strong></li>
          <li><span>Readback</span><strong>{desk.caps?.tts.provider ?? "—"}</strong></li></ul>
        {desk.caps && desk.caps.stt.status !== "ready" && <code className="command">{desk.caps.stt.recovery}</code>}
        <label className="range-label">Speaking speed <input type="range" min="95" max="220" value={desk.speed}
          onChange={(event) => desk.speechSpeed(Number(event.target.value))} /><span>{desk.speed} words/min</span></label>
      </section>
      <section className="card list-card">
        <h2>Local storage</h2>
        <p>Receipts and revisions stay in the local SQLite database. Audio is processed for the turn and discarded.</p>
        <label className="check-label"><input type="checkbox" checked={keep ?? false} disabled={pending || keep === null}
          onChange={(event) => void setting(event.target.checked)} /> Save future transcripts</label>
        <button className="button danger" disabled={pending || desk.busy} onClick={() => void erase()}>Delete local transactions</button>
        {notice && <p role="status">{notice}</p>}
        <p className="muted">Version {desk.caps?.version ?? "1.0.0"}</p>
      </section>
    </div>
  </>;
}

function ReceiptView({ id, go, replace }: { id: string; go: (view: View, id?: string) => void; replace: (id: string, locale: Locale) => void }) {
  const [receipt, setReceipt] = useState<Receipt | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    setReceipt(null); setError("");
    api<Receipt>(txPath(id, "/receipt"), { signal: controller.signal }).then(setReceipt)
      .catch((reason: Error) => { if (!controller.signal.aborted) setError(reason.message); });
    return () => controller.abort();
  }, [id]);
  const path = "/api" + txPath(id, "/receipt");
  const pdfPath = path + "?format=pdf";
  async function share() {
    try {
      if (navigator.share && navigator.canShare) {
        const response = await fetch(pdfPath);
        if (!response.ok) throw new Error("Could not download the receipt.");
        const file = new File([await response.blob()], "TaulSaathi-receipt.pdf", { type: "application/pdf" });
        if (navigator.canShare({ files: [file] })) {
          await navigator.share({ title: "TaulSaathi receipt", files: [file] });
          return;
        }
      }
      const link = document.createElement("a");
      link.href = pdfPath; link.download = "TaulSaathi-receipt.pdf"; link.click();
    } catch (reason) {
      if (!(reason instanceof DOMException && reason.name === "AbortError")) setError((reason as Error).message);
    }
  }
  return <>
    <Header title="Transaction receipt" subtitle={receipt ? "Confirmed " + time(receipt.confirmed_at) + " IST" : "Agreed weights, rate and total."}
      after={<button className="button secondary" onClick={() => go("history")}><Clock3 size={17} /> Receipt history</button>} />
    <ErrorLine message={error} />
    {!receipt && !error && <Loading />}
    {receipt && <>
      {receipt.mode === "demo" && <div className="warning demo-warning"><FlaskConical size={18} /> Simulated demo receipt.</div>}
      <div className="receipt-grid">
        <section className="card transaction-card">
          <div className="transaction-title"><h2>{receipt.id.slice(0, 12)}</h2><span className="state good">Confirmed</span></div>
          <Values tx={receipt} />
          <div className="total-panel"><div><span>Confirmed amount</span><small>Revision {receipt.confirmed_revision}</small></div><strong>{amount(receipt.calculation.total_paise)}</strong></div>
          <div className="receipt-actions"><a className="button solid" href={pdfPath} download><Download size={17} /> PDF</a>
            <a className="button secondary" href={path} download={"TaulSaathi-" + id.slice(0, 9) + ".json"}>JSON</a>
            <button className="button secondary" onClick={() => void share()}><Share2 size={17} /> Share</button></div>
        </section>
        <section className="card list-card"><h2>Revision history</h2>
          <ol className="revisions">{receipt.history.map((rev) => <li key={rev.number}>
            <div><strong>Revision {rev.number}</strong><span>{amount(rev.calculation.total_paise)}</span></div>
            {Object.entries(rev.changes).map(([key, change]) => {
              const field = key as keyof typeof rev.changes;
              const formatValue = (value: string) => field === "material" ? value : field === "rate" ? amount(value) : kg(value);
              return <small key={key}>{fields[field]} {change.old !== null ? formatValue(change.old) + " → " : ""}{formatValue(change.new)}</small>;
            })}
          </li>)}</ol>
          <div className="receipt-note"><ShieldCheck size={17} /><div>SHA-256 content integrity check<code>{receipt.receipt_hash}</code></div></div>
          <p className="muted">Record of an agreed transaction. No payment or GST invoice is issued.</p>
          {receipt.replaces_id && <button className="text-button" onClick={() => go("receipt", receipt.replaces_id ?? "")}>Open original receipt</button>}
          {receipt.replacement_id && <button className="text-button" onClick={() => go("receipt", receipt.replacement_id ?? "")}>Open replacement receipt</button>}
          {receipt.mode !== "demo" && !receipt.replacement_id &&
            <button className="button secondary" onClick={() => replace(receipt.id, receipt.locale)}>Create linked replacement</button>}
        </section>
      </div>
    </>}
  </>;
}

export default function App() {
  const desk = useDesk();
  const [route, setRoute] = useState(pathState);
  useEffect(() => {
    const listen = () => setRoute(pathState());
    window.addEventListener("hashchange", listen);
    return () => window.removeEventListener("hashchange", listen);
  }, []);
  function go(view: View, id = "") {
    if (desk.busy && route.view === "transact") return;
    window.location.hash = view + (id ? "/" + id : "");
    setRoute({ view, id });
  }
  function launch(mode: "live" | "recorded" | "manual") {
    if (mode !== desk.mode || desk.terminal) void desk.restart(mode);
  }
  return <div className="shell">
    <a className="skip-link" href="#main-content">Skip to content</a>
    <aside className="sidebar">
      <button className="brand" onClick={() => go("transact")}><Mark /><span>TaulSaathi<strong>Voice</strong></span></button>
      <nav aria-label="Workspace navigation">
        {NAV.map(({ view, name, icon: Icon }) => <button type="button" key={view}
          aria-current={route.view === view ? "page" : undefined} className={route.view === view ? "active" : undefined}
          onClick={() => go(view)}><Icon size={19} strokeWidth={1.9} /><span>{name}</span></button>)}
      </nav>
      <div className="local-foot"><LockKeyhole size={17} /><span>Local workspace</span></div>
    </aside>
    <main className="main" id="main-content" tabIndex={-1}>
      <div className="main-inner">
        {route.view === "transact" && <DeskView desk={desk} go={go} launch={launch} />}
        {route.view === "history" && <HistoryView go={go} />}
        {route.view === "today" && <TodayView />}
        {route.view === "demo" && <DemoView choose={(scenario) => {
          void desk.restart("demo", scenario.locale, scenario).then(() => go("transact"));
        }} />}
        {route.view === "settings" && <SettingsView desk={desk} />}
        {route.view === "receipt" && <ReceiptView id={route.id} go={go} replace={(id, locale) => {
          void desk.restart("live", locale, null, id).then(() => go("transact"));
        }} />}
        <footer><ShieldCheck size={15} /> Every kilo heard. Every rupee confirmed.</footer>
      </div>
    </main>
  </div>;
}

