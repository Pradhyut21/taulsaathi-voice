import { describe, expect, it } from "vitest";
import { amount, kg, transactionState } from "./format";

describe("transaction formatting", () => {
  it("formats integer paise with two decimal places", () => {
    expect(amount("41400")).toBe("₹414.00");
    expect(amount("0")).toBe("₹0.00");
    expect(amount("900719925474099301").endsWith(".01")).toBe(true);
  });
  it("formats kilograms at gram precision", () => {
    expect(kg("25100")).toBe("25.1 kg");
    expect(kg("1")).toBe("0.001 kg");
    expect(kg()).toBe("—");
  });
  it("labels an empty workspace as a draft", () => {
    expect(transactionState(null)).toBe("Draft");
  });
});
