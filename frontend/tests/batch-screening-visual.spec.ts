import { test } from '@playwright/test';

test.describe('Batch Screening Page - Visual', () => {
  test('desktop screenshot', async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
    await page.setViewportSize({ width: 1920, height: 1080 });
    await page.waitForTimeout(500);
    await page.screenshot({ path: 'test-results/batch-screening-desktop.png', fullPage: true });
  });

  test('mobile screenshot', async ({ page }) => {
    await page.goto('http://localhost:5173');
    await page.waitForLoadState('networkidle');
    await page.setViewportSize({ width: 375, height: 667 });
    await page.waitForTimeout(500);
    await page.screenshot({ path: 'test-results/batch-screening-mobile.png', fullPage: true });
  });
});