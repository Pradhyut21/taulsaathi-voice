import { expect, test } from "@playwright/test";

test("mobile draft, recorded tab, and missing-value protection", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "New transaction" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Confirm transaction" })).toBeDisabled();
  await page.getByRole("button", { name: "Recorded audio" }).click();
  await expect(page.getByRole("heading", { name: "Transcribe a recording" })).toBeVisible();
  await page.getByRole("button", { name: "Live voice" }).click();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(390);
});

test("simulated correction, receipt download, and demo isolation", async ({ page }) => {
  await page.goto("/#demo");
  const card = page.getByRole("heading", { name: "Correct the rate" }).locator("..");
  await card.getByRole("button", { name: "Try scenario" }).click();
  await expect(page.getByText("Simulated demo — sample transcript input.")).toBeVisible();
  await page.getByRole("button", { name: "Send sample turn" }).click();
  await expect(page.getByRole("strong").filter({ hasText: "₹460.00" })).toBeVisible();
  await page.getByRole("button", { name: "Review values and continue" }).click();
  await page.getByRole("button", { name: "Send sample turn" }).click();
  await expect(page.locator(".total-panel strong")).toHaveText("₹414.00");
  await page.getByRole("button", { name: "Review values and continue" }).click();
  await page.getByRole("button", { name: "Send sample turn" }).click();
  await page.getByRole("button", { name: "View receipt" }).click();
  await expect(page.getByRole("heading", { name: "Revision history" })).toBeVisible();
  await expect(page.locator(".revisions")).toContainText("Rate per kg ₹20.00 → ₹18.00");
  const [download] = await Promise.all([page.waitForEvent("download"), page.getByRole("link", { name: "PDF" }).click()]);
  expect(download.suggestedFilename()).toMatch(/^TaulSaathi-.*\.pdf$/);
  await page.getByRole("navigation").getByRole("button", { name: "Receipt history" }).click();
  await page.getByRole("checkbox", { name: "Demo receipts" }).check();
  await expect(page.getByRole("cell", { name: "₹414.00" }).first()).toBeVisible();
});

test("simulated ₹15 versus ₹50 remains unresolved until clarified", async ({ page }) => {
  await page.goto("/#demo");
  await page.getByRole("heading", { name: "Resolve ₹15 or ₹50" }).locator("..").getByRole("button", { name: "Try scenario" }).click();
  await page.getByRole("button", { name: "Send sample turn" }).click();
  await expect(page.getByText("Did you say 15 or 50?")).toBeVisible();
  await expect(page.getByRole("button", { name: "Confirm transaction" })).toBeDisabled();
  await page.getByRole("button", { name: "Send sample turn" }).click();
  await expect(page.locator(".total-panel strong")).toHaveText("₹345.00");
});

