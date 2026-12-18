import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

test("studio root loads cleanly with zero WCAG AA violations", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/");
  await expect(
    page.getByRole("heading", {
      name: /Chakravyuh — CCPA Rule 4\(15\) Behavioral Dark-Pattern Auditor/i,
    }),
  ).toBeVisible();

  const axe = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"])
    .analyze();
  expect(axe.violations).toEqual([]);
});
