import { expect, test } from "@playwright/test";
import { loginAs } from "./helpers";

test.describe("Asset Registration, Labels & Lifecycle Workflows", () => {
  test("registers an asset, views QR/barcode labels, checks out, and checks in", async ({
    page,
  }) => {
    await loginAs(page, "assets@apex.example.com");

    await page.getByRole("link", { name: "Assets Inventory" }).click();
    await expect(page).toHaveURL(/\/assets/);
    await expect(page.getByText("AST-2026-0001")).toBeVisible();

    await page.getByRole("button", { name: /register asset/i }).click();
    await page.getByLabel("Asset Name").fill("E2E Torque Sensor Bench");
    await page.getByLabel("Purchase Cost").fill("4200.00");
    await page.getByLabel("Salvage Value").fill("400.00");
    await page.getByRole("button", { name: "Register Asset" }).last().click();

    await expect(page.getByText("E2E Torque Sensor Bench")).toBeVisible();
    await page.getByText("E2E Torque Sensor Bench").first().click();

    await expect(page).toHaveURL(/\/assets\/.+/);
    await expect(page.getByText("Lifecycle Timeline")).toBeVisible();

    await page.getByRole("button", { name: /qr & barcode/i }).click();
    await expect(page.getByAltText(/QR code for/i)).toBeVisible();
    await expect(page.getByAltText(/Code128 barcode for/i)).toBeVisible();
    await page.getByRole("button", { name: "Done" }).click();

    await page.getByRole("button", { name: /check out/i }).click();
    await page.getByRole("button", { name: /confirm check out/i }).click();
    await expect(page.getByText("Assigned").first()).toBeVisible();

    await page.getByRole("button", { name: /check in/i }).click();
    await page.getByRole("button", { name: /confirm check in/i }).click();
    await expect(page.getByText("In Stock").first()).toBeVisible();
  });
});
