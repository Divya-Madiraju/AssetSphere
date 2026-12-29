import { expect, test } from "@playwright/test";
import { loginAs } from "./helpers";

test.describe("Authentication, Dashboard & Shell Navigation", () => {
  test("signs in, verifies KPIs and charts, toggles dark mode, and opens global search", async ({
    page,
  }) => {
    await loginAs(page, "admin@apex.example.com");

    await expect(page.getByText("Managed Assets").first()).toBeVisible();
    await expect(page.getByText("Net Book Value").first()).toBeVisible();
    await expect(page.getByText("Monthly Financial & Operational Spend")).toBeVisible();

    await page.getByRole("button", { name: /customize layout/i }).click();
    await expect(page.getByRole("dialog", { name: /customize dashboard layout/i })).toBeVisible();
    await page.getByRole("button", { name: /save layout/i }).click();
    await expect(page.getByRole("dialog", { name: /customize dashboard layout/i })).toBeHidden();

    await page.getByRole("button", { name: /switch to dark mode/i }).click();
    await expect(page.locator("html")).toHaveClass(/dark/);
    await page.getByRole("button", { name: /switch to light mode/i }).click();

    await page.getByRole("button", { name: /search assets, work orders/i }).click();
    await page.getByLabel("Global search query").fill("AST-");
    await expect(page.getByRole("dialog", { name: "Global Search" })).toBeVisible();
    await expect(page.getByText(/AST-2026-0001/i).first()).toBeVisible();
    await page.getByRole("button", { name: "Close modal" }).click();
  });
});
