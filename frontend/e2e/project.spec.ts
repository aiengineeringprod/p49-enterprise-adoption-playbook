// End-to-end smoke test against the running stack. Set P49_E2E_KEY to an assessor key from the local .env.
import { expect, test } from "@playwright/test";

const KEY = process.env.P49_E2E_KEY ?? "";

test.skip(!KEY, "Set P49_E2E_KEY to run the browser smoke test");

async function connect(page: import("@playwright/test").Page) {
  await page.goto("/");
  await page.getByLabel("API key").fill(KEY);
  await page.getByRole("button", { name: "Connect" }).click();
  await expect(page.getByText("Connected workspace")).toBeVisible();
}

test("connects, loads illustrative samples, and shows the radar, gaps and plan", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await connect(page);
  await page.getByRole("button", { name: "Load illustrative samples" }).first().click();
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
});

test("check my understanding scores a track and resets", async ({ page }) => {
  await connect(page);
  await page.getByRole("button", { name: "Check My Understanding" }).click();
  const questions = page.locator(".question");
  await expect(questions).toHaveCount(7);
  for (let index = 0; index < 7; index += 1) {
    await questions.nth(index).getByRole("button").first().click();
  }
  await page.getByRole("button", { name: /Check all 7 answers/ }).click();
  await expect(page.getByRole("status")).toContainText("correct");
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.locator(".question").first().getByRole("button").first()).toHaveAttribute("aria-pressed", "false");
});

test("API Explorer lists operations from the live spec", async ({ page }) => {
  await connect(page);
  await page.getByRole("button", { name: "API Explorer" }).click();
  await expect(page.getByText("/api/v1/assessments").first()).toBeVisible();
});
