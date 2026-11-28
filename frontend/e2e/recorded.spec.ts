import { expect, test } from "@playwright/test";

test.skip(process.env.TAULSAATHI_REAL_AUDIO !== "1", "Enable after installing local ASR and eSpeak.");

test("actual English ASR, complete readback, correction and recorded confirmation", async ({ page }) => {
  test.setTimeout(200000);
  await page.addInitScript(() => localStorage.setItem("taulsaathi-speed", "220"));
  await page.route("**/*", async (route) => {
    const request = new URL(route.request().url());
    if (request.hostname === "127.0.0.1" || request.hostname === "localhost") await route.continue();
    else await route.abort();
  });
  await page.goto("/");
  await expect(page.getByText("Local voice ready")).toBeVisible({ timeout: 90000 });
  await page.getByRole("button", { name: "Recorded audio" }).click();
  const picker = page.getByRole("combobox", { name: "Synthetic audio samples" });
  const send = async (clip: string, differs = true) => {
    await picker.selectOption(clip);
    await expect(page.getByText(clip + ".wav")).toBeVisible();
    await page.getByRole("button", { name: "Transcribe clip" }).click();
    if (differs) await expect(page.getByRole("button", { name: "Transcribe clip" })).toBeEnabled({ timeout: 45000 });
  };
  await send("en-paper");
  await expect(page.locator(".total-panel strong")).toHaveText("₹460.00", { timeout: 30000 });
  await expect(page.getByText("Ready to confirm")).toBeVisible({ timeout: 35000 });
  await send("en-correction");
  for (const clip of ["en-rate-eighteen", "en-rate-eighteen", ...Array<string>(4).fill("en-rate-digits")]) {
    if (!await page.getByText("Needs clarification").isVisible()) break;
    await expect(page.getByRole("button", { name: "Confirm transaction" })).toBeDisabled();
    await send(clip);
  }
  await expect(page.locator(".total-panel strong")).toHaveText("₹414.00", { timeout: 30000 });
  await expect(page.getByText("Ready to confirm")).toBeVisible({ timeout: 35000 });
  await send("en-confirm", false);
  const repeat = page.getByText("Please say confirm once more");
  await expect(page.getByRole("button", { name: "View receipt" }).or(repeat)).toBeVisible({ timeout: 30000 });
  if (await repeat.isVisible()) await send("en-confirm", false);
  await expect(page.getByRole("button", { name: "View receipt" })).toBeVisible({ timeout: 30000 });
  await page.getByRole("button", { name: "View receipt" }).click();
  await expect(page.getByRole("heading", { name: "Transaction receipt" })).toBeVisible();
  await expect(page.locator(".total-panel strong")).toHaveText("₹414.00");
});

