import { test } from '@playwright/test';

test.describe('Single Screening - Visual', () => {
  test('desktop screenshot 1920x1080', async ({ page }) => {
    await page.goto('http://localhost:5173/single-screen');
    await page.waitForLoadState('networkidle');
    await page.setViewportSize({ width: 1920, height: 1080 });
    await page.waitForTimeout(500);
    await page.screenshot({ path: 'test-results/single-screening-desktop.png', fullPage: true });
  });

  test('desktop screenshot 1280x720', async ({ page }) => {
    await page.goto('http://localhost:5173/single-screen');
    await page.waitForLoadState('networkidle');
    await page.setViewportSize({ width: 1280, height: 720 });
    await page.waitForTimeout(500);
    await page.screenshot({ path: 'test-results/single-screening-1280.png', fullPage: true });
  });

  test('mobile screenshot 375x667', async ({ page }) => {
    await page.goto('http://localhost:5173/single-screen');
    await page.waitForLoadState('networkidle');
    await page.setViewportSize({ width: 375, height: 667 });
    await page.waitForTimeout(500);
    await page.screenshot({ path: 'test-results/single-screening-mobile.png', fullPage: true });
  });
});