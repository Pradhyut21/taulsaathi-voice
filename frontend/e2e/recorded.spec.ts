import { expect, test } from "@playwright/test";

test("actual English ASR, complete readback, correction and recorded confirmation", async ({ page }) => {
  test.skip(process.env.TAULSAATHI_REAL_AUDIO !== "1", "Enable after installing local ASR and eSpeak.");
  test.setTimeout(150000);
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
  await picker.selectOption("en-paper");
  await expect(page.getByText("en-paper.wav")).toBeVisible();
  await page.getByRole("button", { name: "Transcribe clip" }).click();
  await expect(page.locator(".total-panel strong")).toHaveText("₹460.00", { timeout: 30000 });
  await expect(page.getByText("Ready to confirm")).toBeVisible({ timeout: 35000 });
  await picker.selectOption("en-correction");
  await expect(page.getByText("en-correction.wav")).toBeVisible();
  await page.getByRole("button", { name: "Transcribe clip" }).click();
  await expect(page.locator(".total-panel strong")).toHaveText("₹414.00", { timeout: 30000 });
  await expect(page.getByText("Ready to confirm")).toBeVisible({ timeout: 35000 });
  await picker.selectOption("en-confirm");
  await expect(page.getByText("en-confirm.wav")).toBeVisible();
  await page.getByRole("button", { name: "Transcribe clip" }).click();
  await expect(page.getByRole("button", { name: "View receipt" })).toBeVisible({ timeout: 30000 });
  await page.getByRole("button", { name: "View receipt" }).click();
  await expect(page.locator(".total-panel strong")).toHaveText("₹414.00");
});

