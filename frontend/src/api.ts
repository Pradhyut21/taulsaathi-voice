export type Locale = "en" | "kn" | "hi";
export type Mode = "live" | "recorded" | "demo" | "manual";
export type Field = "material" | "gross" | "tare" | "rate";
export type Status = "IDLE" | "LISTENING" | "TRANSCRIBING" | "EXTRACTING" | "CLARIFYING" | "REVIEWING" | "AWAITING_CONFIRMATION" | "CONFIRMED" | "CANCELLED" | "ERROR";

export interface Transaction {
  id: string;
  locale: Locale;
  mode: Mode;
  state: Status;
  values: Partial<Record<Field, string>>;
  calculation: { net_g?: string; total_paise?: string };
  issues: Partial<Record<Field, string>>;
  prompt: string;
  transcript: string | null;
  revision: number;
  review_token: string | null;
  active_field: Field | null;
  confirmed_revision: number | null;
  confirmed_at?: string;
  confirmation_source?: string;
  created_at: string;
  replaces_id?: string | null;
  replacement_id?: string | null;
  alternatives: Array<number | string>;
  agreement: Record<string, string>;
}

export interface Revision {
  number: number;
  created_at: string;
  changes: Partial<Record<Field, { old: string | null; new: string }>>;
  calculation: Transaction["calculation"];
}

export interface Receipt extends Transaction {
  receipt_hash: string;
  history: Revision[];
  replacement_id?: string | null;
}

export interface Capabilities {
  stt: { provider: string; model: string; status: string; location: string; recovery: string };
  tts: { provider: string; status: string; location: string };
  verifier: { provider: string; languages: Record<Locale, string> };
  version: string;
}

export interface Scenario {
  id: string;
  name: string;
  locale: Locale;
  description: string;
  turns: string[];
  expected: string;
}

export interface Summary {
  day: string;
  count: number;
  net_g: string;
  total_paise: string;
  corrected: number;
  materials: Array<{ material: string; count: number; net_g: string }>;
}

export class ApiError extends Error {
  readonly code: string;
  constructor(message: string, code: string) {
    super(message);
    this.code = code;
  }
}

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch("/api" + path, init);
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const issue = body?.error;
    throw new ApiError([issue?.message ?? "The app could not reach the server.", issue?.recovery].filter(Boolean).join(" "), issue?.code ?? "REQUEST_FAILED");
  }
  return response.json() as Promise<T>;
}

export function write(method: string, body?: object): RequestInit {
  return { method, headers: { "Content-Type": "application/json" }, body: body ? JSON.stringify(body) : undefined };
}

export function txPath(id: string, action = "") {
  return "/transactions/" + encodeURIComponent(id) + action;
}

