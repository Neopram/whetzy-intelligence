import { expect, test } from "@playwright/test";

test("WI Headquarters loads and division navigation remains interactive", async ({ page }) => {
  const pageErrors: string[] = [];
  page.on("pageerror", (error) => pageErrors.push(error.message));

  await page.goto("/");
  await expect(page).toHaveTitle("WI Headquarters · Mission Control");
  await expect(page.getByRole("navigation", { name: "Main navigation" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Mission board" })).toBeVisible();
  await expect(page.getByRole("img", { name: "Interactive architectural office floor plan" })).toBeVisible();

  const financialFloor = page.locator('.floor-button[data-floor="financial"]');
  await financialFloor.click();
  await expect(financialFloor).toHaveClass(/active/);
  await expect(page.locator("#floor-title")).toHaveText("FINANCIAL HEADQUARTERS");

  const coreFloor = page.locator('.floor-button[data-floor="core"]');
  await coreFloor.click();
  await expect(coreFloor).toHaveClass(/active/);
  await expect(page.locator("#floor-title")).toHaveText("WI CORE · EXECUTIVE CAMPUS");

  expect(pageErrors).toEqual([]);
});
