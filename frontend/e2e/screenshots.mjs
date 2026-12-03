// Captures the running app with Playwright. Run with node directly (not npx):
//   P49_E2E_KEY=<assessor key> P49_OUT_DIR=<abs path to docs/screenshots> node e2e/screenshots.mjs
// The key is read from the environment and never written to disk.
import { mkdirSync } from "node:fs";
import { join } from "node:path";
import { chromium } from "@playwright/test";

const BASE = process.env.P49_BASE_URL || "http://127.0.0.1:5249";
const KEY = process.env.P49_E2E_KEY;
const OUT = process.env.P49_OUT_DIR;
if (!KEY || !OUT) {
  console.error("Set P49_E2E_KEY and P49_OUT_DIR");
  process.exit(2);
}
mkdirSync(OUT, { recursive: true });

const browser = await chromium.launch({ headless: true });
const context = await browser.newContext({ viewport: { width: 1440, height: 1100 }, reducedMotion: "reduce" });
const page = await context.newPage();
const errors = [];
page.on("pageerror", (error) => errors.push(error.message));
let count = 0;

const shot = async (name) => {
  await page.waitForTimeout(350);
  await page.screenshot({ path: join(OUT, `${name}.png`), fullPage: false });
  count += 1;
  console.log("captured", name);
};
const go = async (label) => {
  await page.getByRole("button", { name: label, exact: true }).first().click();
  await page.waitForTimeout(250);
};

await page.goto(BASE + "/");
await page.getByLabel("API key").fill(KEY);
await page.getByRole("button", { name: "Connect" }).click();
await page.getByText("Connected workspace").waitFor();
await shot("01-assessment-form");

await page.getByRole("button", { name: "Load illustrative samples" }).first().click();
await page.getByText("Loaded the ILLUSTRATIVE samples", { exact: false }).waitFor();
await go("Maturity Radar");
await page.getByRole("img", { name: /Maturity radar by domain/i }).waitFor();
await shot("02-maturity-radar");

await go("Gap List");
await page.getByRole("list", { name: "Gaps by priority" }).waitFor();
await shot("03-gap-list");

await go("Adoption Plan");
await page.getByRole("button", { name: "Export Markdown" }).waitFor();
await shot("04-adoption-plan");

await go("About this Project");
await page.getByRole("heading", { name: "About this Project" }).waitFor();
await shot("05-about-project");

await go("Code Explained");
await page.getByRole("tab", { name: "scoring" }).click();
await page.getByLabel("Source of scoring").waitFor();
await shot("06-code-explained");

await go("Tools & Frameworks");
await page.getByRole("heading", { name: "Tools & Frameworks" }).waitFor();
await shot("07-tools-frameworks");

await go("Term Glossary");
await page.getByRole("heading", { name: "Term Glossary" }).waitFor();
await shot("08-term-glossary");

await go("API Explorer");
await page.getByText("/api/v1/assessments").first().waitFor();
await shot("09-api-explorer");

await page.getByRole("button", { name: "Check My Understanding" }).click();
await page.getByRole("heading", { name: "Check My Understanding" }).waitFor();
await shot("10-check-my-understanding");

await browser.close();
console.log(`captured ${count} screenshots`);
if (errors.length) {
  console.error("page errors:", errors);
  process.exit(1);
}
