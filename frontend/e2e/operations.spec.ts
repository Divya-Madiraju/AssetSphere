import { expect, test } from "@playwright/test";
import { loginAs } from "./helpers";

test.describe("Maintenance, Procurement & Finance Operations", () => {
  test("executes work order, requisition approval flow, and depreciation schedule preview", async ({
    page,
  }) => {
    await loginAs(page, "admin@apex.example.com");

    // Maintenance & Calendar
    await page.getByRole("link", { name: "Maintenance" }).click();
    await expect(page.getByText("Maintenance & Work Orders")).toBeVisible();
    await page.getByRole("button", { name: /new work order/i }).click();
    await page.getByLabel("Work Order Title").fill("E2E Spindle Balance Verification");
    await page.getByRole("button", { name: "Create Work Order" }).click();
    await expect(page.getByText("E2E Spindle Balance Verification")).toBeVisible();

    await page.getByRole("button", { name: /maintenance calendar/i }).click();
    await expect(page.getByText("Scheduled preventive cycles")).toBeVisible();

    // Procurement
    await page.getByRole("link", { name: "Procurement" }).click();
    await expect(page.getByText("Procurement & Receiving")).toBeVisible();
    await page.getByRole("button", { name: /new requisition/i }).click();
    await page.getByLabel("Requisition Title").fill("E2E Calibration Scope Order");
    await page.getByLabel("Item Description").fill("Tektronix MSO44 Scope");
    await page.getByRole("button", { name: /save requisition/i }).click();
    await expect(page.getByText("E2E Calibration Scope Order")).toBeVisible();

    await page.getByRole("button", { name: /^budgets/i }).click();
    await expect(page.getByText(/Allocated/i).first()).toBeVisible();

    // Finance & Depreciation
    await page.getByRole("link", { name: "Depreciation & Finance" }).click();
    await expect(page.getByText("Depreciation & Fixed Asset Finance")).toBeVisible();
    await page.getByText("Haas UMC-750 5-Axis CNC").first().click();
    await expect(page.getByText(/Depreciation Schedule/i)).toBeVisible();
    await page.getByRole("button", { name: "Close modal" }).click();

    await page.getByRole("button", { name: /dispose asset/i }).click();
    await expect(page.getByText("Net Book Value").last()).toBeVisible();
    await page.getByRole("button", { name: "Cancel" }).click();
  });
});
