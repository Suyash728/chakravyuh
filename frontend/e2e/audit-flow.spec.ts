import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test("full deceptive -> compliant -> SHA-256 dossier verification audit flow passes WCAG AA", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/");

  // 1. Run deceptive preset
  await page.getByRole("button", { name: /Audit Deceptive FlyKart Checkout/i }).click();
  await expect(page.getByText("Audit Complete")).toBeVisible({ timeout: 25_000 });
  await expect(page.getByTestId("evidence-viewport")).toBeVisible();
  await expect(page.getByTestId("deterministic-pill").first()).toBeVisible();
  await expect(page.locator('[data-testid^="bbox-overlay-"]').first()).toBeVisible();

  const axeCockpit = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
    .analyze();
  expect(axeCockpit.violations).toEqual([]);

  // 2. Switch to compliant preset and unlock Rule 4(15) dossier
  await page.getByRole("button", { name: /Clean Store \(Compliant\)/i }).click();
  await expect(
    page.getByRole("button", { name: /Rule 4\(15\) Compliant — Export Signed Dossier/i }),
  ).toBeVisible({ timeout: 25_000 });

  await page
    .getByRole("button", { name: /Rule 4\(15\) Compliant — Export Signed Dossier/i })
    .click();
  await expect(page.getByTestId("dossier-drawer")).toBeVisible();

  // 3. Verify valid SHA-256 signature, then trigger 1-byte tamper rejection
  await page.getByRole("button", { name: /Verify Signature/i }).click();
  await expect(page.getByTestId("verify-status-banner")).toContainText("VALID (SHA-256 Match)");

  await page.getByRole("button", { name: /Simulate Tamper/i }).click();
  await expect(page.getByTestId("verify-status-banner")).toContainText(
    "INVALID — Manifest Tampered",
  );

  // Reset back to verified state for clean final screenshot & axe scan
  await page.getByRole("button", { name: /Verify Signature/i }).click();
  await expect(page.getByTestId("verify-status-banner")).toContainText("VALID (SHA-256 Match)");

  const axeDossier = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
    .analyze();
  expect(axeDossier.violations).toEqual([]);
});
