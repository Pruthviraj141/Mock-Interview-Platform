import { test, expect } from "@playwright/test";

test("has title and navigates to signup", async ({ page }) => {
  await page.goto("/");
  await expect(page).toHaveTitle(/AI Placement Arena/);
  await page.getByRole("link", { name: "Start a mock interview" }).click();
  await expect(page).toHaveURL(/.*signup/);
});

test("dashboard loads", async ({ page }) => {
  await page.goto("/dashboard");
  await expect(page.getByText("Loading dashboard...")).toBeVisible();
});

