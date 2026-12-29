import { expect, test } from "@playwright/test";
import { loginAs, signOut } from "./helpers";

test.describe("Warranties, Inspections, Analytics, Governance & RBAC", () => {
  test("verifies warranties, inspections, analytics exports, audit logs, settings, and RBAC", async ({
    page,
  }) => {
    await loginAs(page, "admin@apex.example.com");

    await page.getByRole("link", { name: "Warranties & Contracts" }).click();
    await expect(page.getByText("Warranties, Contracts & Claims")).toBeVisible();
    await page.getByRole("button", { name: /^vendor contracts/i }).click();

    await page.getByRole("link", { name: "Inspections" }).click();
    await expect(page.getByText("Safety & Quality Inspections")).toBeVisible();
    await page.getByRole("button", { name: /checklist templates/i }).click();

    await page.getByRole("link", { name: "Analytics & Reports" }).click();
    await expect(page.getByText("Enterprise Analytics & Reporting")).toBeVisible();
    await expect(page.getByText("Executive Report Exports")).toBeVisible();

    await page.getByRole("link", { name: "Audit Trail" }).click();
    await expect(page.getByText("Immutable Audit Trail")).toBeVisible();

    await page.getByRole("link", { name: "Notifications" }).click();
    await expect(page.getByText("Notification Center")).toBeVisible();

    await page.getByRole("link", { name: "Settings" }).click();
    await expect(page.getByText("Administration & Settings")).toBeVisible();
    await page.getByRole("button", { name: /users & rbac/i }).click();
    await expect(page.getByText("RBAC Role Permission Matrix")).toBeVisible();
    await page.getByRole("button", { name: /organization structure/i }).click();
    await expect(page.getByText("Asset Categories")).toBeVisible();

    // Super Admin tenant switcher visibility check
    await signOut(page);
    await loginAs(page, "superadmin@assetsphere.example.com");
    await expect(page.getByLabel("Active tenant organization")).toBeVisible();

    // Viewer RBAC enforcement check
    await signOut(page);
    await loginAs(page, "viewer@apex.example.com");
    await expect(page.getByRole("link", { name: "Audit Trail" })).toBeHidden();
  });
});
