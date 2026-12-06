import { expect, test } from "@playwright/test";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const KEY = process.env.P49_ASSESSOR_KEY || process.env.P49_E2E_KEY;

test.afterAll(() => {
  execFileSync(process.execPath, [fileURLToPath(new URL("./screenshots.mjs", import.meta.url))], {
    env: process.env,
    stdio: "inherit",
    timeout: 120000,
  });
});

async function connect(page: import("@playwright/test").Page) {
  await page.goto("/");
  if (!KEY) throw new Error("P49_ASSESSOR_KEY is required for browser testing");
  await page.getByLabel("API key").fill(KEY);
  await page.getByRole("button", { name: "Connect" }).click();
  await expect(page.getByRole("heading", { name: "Adoption readiness questionnaire" })).toBeVisible();
  await expect(page.getByLabel("API key")).toHaveCount(0);
}

test("connects, loads illustrative samples, and shows the radar, gaps and plan", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await connect(page);
  const loaded = page.waitForResponse((response) =>
    response.request().method() === "POST" && new URL(response.url()).pathname === "/api/v1/assessments/samples");
  await page.getByRole("button", { name: "Load illustrative samples" }).first().click();
  expect((await loaded).status()).toBe(201);
  await expect(page.getByText("Loaded the ILLUSTRATIVE samples", { exact: false })).toBeVisible();
  await page.getByRole("button", { name: "Maturity Radar", exact: true }).click();
  await expect(page.getByRole("img", { name: /Maturity radar by domain/i })).toBeVisible();
  await expect(page.getByText("ILLUSTRATIVE", { exact: false }).first()).toBeVisible();
  await page.getByRole("button", { name: "Gap List", exact: true }).click();
  await expect(page.getByRole("list", { name: "Gaps by priority" })).toBeVisible();
  await page.getByRole("button", { name: "Adoption Plan", exact: true }).click();
  await expect(page.getByRole("button", { name: "Export Markdown" })).toBeVisible();
  expect(errors).toEqual([]);
});

test("questionnaire keeps scoring disabled until every answer is given", async ({ page }) => {
  await connect(page);
  await page.getByRole("button", { name: "Assessment", exact: true }).click();
  await expect(page.getByRole("button", { name: /Score assessment/ })).toBeDisabled();
  await expect(page.getByText(/0 of 17 answered/)).toBeVisible();
  const domains = page.getByRole("tab");
  for (let index = 0; index < await domains.count(); index += 1) {
    await domains.nth(index).click();
    const groups = page.getByRole("radiogroup");
    for (let question = 0; question < await groups.count(); question += 1) {
      await groups.nth(question).locator("label").last().click();
      await expect(groups.nth(question).getByRole("radio").last()).toBeChecked();
    }
  }
  await page.getByLabel("Assessment name", { exact: true }).fill(`Illustrative browser review ${Date.now()}`);
  await expect(page.getByText(/17 of 17 answered/)).toBeVisible();
  const scored = page.waitForResponse((response) =>
    response.request().method() === "POST" && new URL(response.url()).pathname === "/api/v1/assessments");
  await page.getByRole("button", { name: "Score assessment", exact: true }).click();
  const scoreResponse = await scored;
  expect(scoreResponse.status()).toBe(201);
  const assessment = await scoreResponse.json();
  expect(assessment.scorecard).toMatchObject({ overall_score: 100, readiness: "ready", gate_failures: [] });
  expect(assessment.scorecard.domains).toHaveLength(5);
  expect(assessment.gaps).toEqual([]);
  await expect(page.locator(".overall-score")).toHaveText("100.0");
  await page.getByRole("button", { name: "Adoption Plan", exact: true }).click();
  const exported = page.waitForResponse((response) =>
    new URL(response.url()).pathname === `/api/v1/assessments/${assessment.id}/plan/export`);
  const downloaded = page.waitForEvent("download");
  await page.getByRole("button", { name: "Export JSON", exact: true }).click();
  const exportResponse = await exported;
  expect(exportResponse.status()).toBe(200);
  expect((await exportResponse.json()).plan).toEqual(assessment.plan);
  expect((await downloaded).suggestedFilename()).toMatch(/\.json$/);
});

test("check my understanding scores a track and resets", async ({ page }) => {
  await connect(page);
  await page.getByRole("button", { name: "Check My Understanding" }).click();
  const questions = page.locator(".question");
  const count = await questions.count();
  expect(count).toBeGreaterThanOrEqual(7);
  for (let index = 0; index < count; index += 1) {
    await questions.nth(index).getByRole("button").first().click();
  }
  await page.getByRole("button", { name: /Check all \d+ answers/ }).click();
  await expect(page.locator(".quiz-score[role='status']")).toContainText(`/ ${count} correct`);
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.locator(".question").first().getByRole("button").first()).toHaveAttribute("aria-pressed", "false");
});

test("API Explorer lists operations from the live spec", async ({ page }) => {
  await connect(page);
  await page.getByRole("button", { name: "API Explorer" }).click();
  await expect(page.getByText("/api/v1/assessments").first()).toBeVisible();
});

test("keeps mobile questionnaire controls within the viewport", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await connect(page);
  await expect(page.getByRole("heading", { name: "Adoption readiness questionnaire" })).toBeVisible();
  const layout = await page.evaluate(() => ({
    overflow: document.documentElement.scrollWidth - window.innerWidth,
    elements: Array.from(document.querySelectorAll("main *")).map((element) => ({
      tag: element.tagName,
      className: element.className,
      width: Math.round(element.getBoundingClientRect().width),
      right: Math.round(element.getBoundingClientRect().right),
    })).filter((element) => element.right > window.innerWidth + 1).slice(0, 12),
  }));
  expect(layout.overflow, JSON.stringify(layout.elements)).toBeLessThanOrEqual(1);
});
