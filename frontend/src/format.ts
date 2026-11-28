import type { Field, Locale, Transaction } from "./api";

export const languages: Record<Locale, string> = { en: "English", kn: "ಕನ್ನಡ", hi: "हिन्दी" };
export const fields: Record<Field | "net", string> = {
  material: "Material", gross: "Gross weight", tare: "Container", net: "Net weight", rate: "Rate per kg",
};
export const MATERIALS = ["paper", "newspaper", "cardboard", "plastic", "iron", "aluminium", "copper", "glass", "mixed scrap"];

export function amount(paise?: string) {
  if (paise === undefined) return "—";
  const value = BigInt(paise);
  return "₹" + (value / 100n).toLocaleString("en-IN") + "." + (value % 100n).toString().padStart(2, "0");
}

export function kg(grams?: string) {
  if (grams === undefined) return "—";
  const value = BigInt(grams);
  const sub = (value % 1000n).toString().padStart(3, "0").replace(/0+$/, "");
  return (value / 1000n).toLocaleString("en-IN") + (sub ? "." + sub : "") + " kg";
}

export function label(field: Field | "net", tx: Transaction | null) {
  if (!tx) return "—";
  if (field === "material") return tx.values.material ?? "—";
  if (field === "net") return kg(tx.calculation.net_g);
  if (field === "rate") return amount(tx.values.rate);
  return kg(tx.values[field]);
}

export function time(iso?: string) {
  return iso ? new Intl.DateTimeFormat("en-IN", {
    dateStyle: "medium", timeStyle: "short", timeZone: "Asia/Kolkata",
  }).format(new Date(iso)) : "—";
}

export function transactionState(tx: Transaction | null) {
  if (tx?.state === "CONFIRMED") return "Confirmed";
  if (tx?.state === "CANCELLED") return "Cancelled";
  if (tx?.state === "CLARIFYING") return "Needs clarification";
  if (tx?.state === "REVIEWING") return "Reviewing";
  if (tx?.state === "AWAITING_CONFIRMATION") return "Ready to confirm";
  return "Draft";
}

