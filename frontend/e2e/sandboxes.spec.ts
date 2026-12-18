import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test("deceptive sandbox escalates total ₹1,299 -> ₹1,548 -> ₹1,747 and resets timer on reload", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/sandbox/deceptive");

  await expect(page.locator("[data-audit-price-total]")).toHaveText("₹1,299");
  await expect(page.locator("[data-audit-timer]")).toContainText("05:00");

  // Wait > 2s to verify timer ticks down, then reload and verify reset back to 05:00
  await page.waitForTimeout(2100);
  await expect(page.locator("[data-audit-timer]")).not.toContainText("05:00");
  await page.reload();
  await expect(page.locator("[data-audit-timer]")).toContainText("05:00");

  await page.locator('[data-audit-next="1"]').click();
  await expect(page.locator('[data-audit-addon="trip-shield"]')).toBeChecked();
  await expect(page.locator("[data-audit-price-total]")).toHaveText("₹1,548");

  await page.locator("[data-audit-accept]").click();
  await expect(page.locator('[data-audit-fee="platform-handling"]')).toBeVisible();
  await expect(page.locator("[data-audit-price-total]")).toHaveText("₹1,747");

  await page.locator('[data-audit-next="3"]').click();
  await expect(page.getByRole("heading", { name: /Step 4: Order/i })).toBeVisible();
});

test("compliant sandbox keeps total at ₹1,299 across steps and passes axe-core", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/sandbox/compliant");

  await expect(page.locator("[data-audit-price-total]")).toHaveText("₹1,299");
  await expect(page.locator("[data-audit-timer]")).toHaveCount(0);

  const axeStep1 = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
    .analyze();
  expect(axeStep1.violations).toEqual([]);

  await page.locator('[data-audit-next="1"]').click();
  await expect(page.locator('[data-audit-addon="trip-shield"]')).not.toBeChecked();
  await expect(page.locator("[data-audit-price-total]")).toHaveText("₹1,299");

  const axeStep2 = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
    .analyze();
  expect(axeStep2.violations).toEqual([]);

  await page.locator("[data-audit-decline]").click();
  await expect(page.locator('[data-audit-fee="platform-handling"]')).toHaveCount(0);
  await expect(page.locator("[data-audit-price-total]")).toHaveText("₹1,299");

  const axeStep3 = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
    .analyze();
  expect(axeStep3.violations).toEqual([]);

  await page.locator('[data-audit-next="3"]').click();
  await expect(page.getByRole("heading", { name: /Step 4: Order/i })).toBeVisible();
});
