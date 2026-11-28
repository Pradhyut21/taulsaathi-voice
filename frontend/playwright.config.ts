import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  timeout: 90000,
  retries: 0,
  workers: 1,
  use: {
    baseURL: process.env.TAULSAATHI_URL ?? "http://127.0.0.1:3000",
    viewport: { width: 390, height: 844 },
    launchOptions: { executablePath: process.env.TAULSAATHI_BROWSER, args: ["--disable-gpu"] },
  },
});
