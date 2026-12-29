import { expect, type Page } from "@playwright/test";

export const DEMO_PASSWORD = process.env.E2E_DEMO_PASSWORD || "AssetSphere#2026";

export async function loginAs(
  page: Page,
  email: string = "admin@apex.example.com",
  password: string = DEMO_PASSWORD
) {
  await page.goto("/login");
  await page.getByLabel("Work Email").fill(email);
  await page.getByLabel("Password").fill(password);
  await page.getByRole("button", { name: /sign in/i }).click();
  await expect(page).toHaveURL(/\/dashboard/);
  await expect(page.getByText("Enterprise Command Center")).toBeVisible();
}

export async function signOut(page: Page) {
  await page.getByRole("button", { name: /sign out/i }).click();
  await expect(page).toHaveURL(/\/login/);
  await expect(page.getByLabel("Work Email")).toBeVisible();
}
