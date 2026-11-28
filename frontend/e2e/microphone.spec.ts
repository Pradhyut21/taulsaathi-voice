import { expect, test } from "@playwright/test";

test("handles microphone denial and suggests recovery", async ({ page }) => {
  await page.route("**/api/capabilities", async (route) => {
    const response = await route.fetch();
    const capabilities = await response.json();
    capabilities.stt.status = "ready";
    await route.fulfill({ response, json: capabilities });
  });
  await page.addInitScript(() => {
    navigator.mediaDevices.getUserMedia = async () => { throw new DOMException("Test denied access", "NotAllowedError"); };
  });
  await page.goto("/");
  await expect(page.getByText("Local voice ready")).toBeVisible();
  await page.getByRole("button", { name: "Start recording" }).click();
  await expect(page.getByRole("alert")).toContainText("Microphone permission was denied");
});

test("browser recording, actual ASR and audio readback for a simulated microphone feed", async ({ page }) => {
  test.skip(process.env.TAULSAATHI_REAL_MICROPHONE !== "1", "Enable once synthetic fixtures, ASR and eSpeak are available.");
  test.setTimeout(150000);
  await page.addInitScript(() => {
    localStorage.setItem("taulsaathi-speed", "220");
    const clips = ["en-paper", "en-correction", "en-confirm"];
    let turn = 0;
    navigator.mediaDevices.getUserMedia = async () => {
      const clip = clips[turn++];
      if (!clip) throw new DOMException("No remaining fixture", "NotFoundError");
      const response = await fetch("/api/speech/samples/" + clip);
      const context = new AudioContext();
      const data = await context.decodeAudioData(await response.arrayBuffer());
      const destination = context.createMediaStreamDestination();
      const source = context.createBufferSource();
      source.buffer = data;
      source.connect(destination);
      await context.resume();
      source.start(context.currentTime + 0.36);
      source.onended = () => { setTimeout(() => void context.close(), 2600); };
      return destination.stream;
    };
  });
  await page.goto("/");
  await expect(page.getByText("Local voice ready")).toBeVisible({ timeout: 85000 });
  const start = page.getByRole("button", { name: "Start recording" });
  await start.click();
  await expect(page.locator(".total-panel strong")).toHaveText("₹460.00", { timeout: 42000 });
  await expect(page.getByText("Ready to confirm")).toBeVisible({ timeout: 32000 });
  await start.click();
  await expect(page.locator(".total-panel strong")).toHaveText("₹414.00", { timeout: 42000 });
  await expect(page.getByText("Ready to confirm")).toBeVisible({ timeout: 32000 });
  await start.click();
  await expect(page.getByRole("button", { name: "View receipt" })).toBeVisible({ timeout: 25000 });
  const response = page.waitForResponse((item) => item.url().endsWith("/receipt"));
  await page.getByRole("button", { name: "View receipt" }).click();
  const result = await (await response).json();
  expect(result.confirmation_source).toBe("voice");
  expect(result.confirmed_revision).toBe(2);
});
