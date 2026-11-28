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

test.describe("simulated microphone feed", () => {
  test.skip(process.env.TAULSAATHI_REAL_MICROPHONE !== "1", "Enable once synthetic fixtures, ASR and eSpeak are available.");
  test("browser recording, actual ASR and audio readback", async ({ page }) => {
  test.setTimeout(240000);
  await page.addInitScript(() => {
    localStorage.setItem("taulsaathi-speed", "220");
    let clip = "en-paper";
    window.addEventListener("taulsaathi-fixture", (evt) => { clip = (evt as CustomEvent<string>).detail; });
    navigator.mediaDevices.getUserMedia = async () => {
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
  const send = async (clip: string) => {
    await page.evaluate((value) => window.dispatchEvent(new CustomEvent("taulsaathi-fixture", { detail: value })), clip);
    const request = page.waitForResponse((response) => response.request().url().endsWith("/audio"),
      { timeout: 55000 });
    await start.click();
    const response = await request;
    expect(response.ok()).toBeTruthy();
    return response.json();
  };
  await send("en-paper");
  await expect(page.locator(".total-panel strong")).toHaveText("₹460.00", { timeout: 42000 });
  await expect(page.getByText("Ready to confirm")).toBeVisible({ timeout: 32000 });
  let result = await send("en-correction");
  for (const clip of ["en-rate-eighteen", "en-rate-eighteen", ...Array<string>(4).fill("en-rate-digits")]) {
    if (result.state !== "CLARIFYING") break;
    result = await send(clip);
  }
  await expect(page.locator(".total-panel strong")).toHaveText("₹414.00", { timeout: 42000 });
  await expect(page.getByText("Ready to confirm")).toBeVisible({ timeout: 32000 });
  result = await send("en-confirm");
  if (result.state === "AWAITING_CONFIRMATION") await send("en-confirm");
  await expect(page.getByRole("button", { name: "View receipt" })).toBeVisible({ timeout: 25000 });
  const response = page.waitForResponse((item) => item.url().endsWith("/receipt"));
  await page.getByRole("button", { name: "View receipt" }).click();
  const receipt = await (await response).json();
  expect(receipt.confirmation_source).toBe("voice");
  expect(receipt.confirmed_revision).toBe(2);
  });
});
