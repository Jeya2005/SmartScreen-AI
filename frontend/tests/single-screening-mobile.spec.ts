import { test, expect } from '@playwright/test';

test.describe('Single Screening Page - Mobile', () => {
  test.use({ viewport: { width: 375, height: 667 } });

  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173/single-screen');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(500);
  });

  test('should show mobile bottom navigation', async ({ page }) => {
    const mobileNav = page.locator('nav[aria-label="Mobile navigation"]');
    await expect(mobileNav).toBeVisible();

    const navItems = mobileNav.locator('button');
    await expect(navItems).toHaveCount(4);
  });

  test('should hide desktop navigation rail', async ({ page }) => {
    const navRail = page.locator('nav[aria-label="Main navigation"]');
    await expect(navRail).toBeHidden();
  });

  test('should have hamburger menu in header', async ({ page }) => {
    const menuBtn = page.locator('header[role="banner"] button[aria-label="Menu"]');
    await expect(menuBtn).toBeVisible();
  });

  test('should stack panels vertically', async ({ page }) => {
    const configPanel = page.locator('main >> .grid >> .sticky.top-20').first();
    const evalPanel = page.locator('main >> .grid >> .lg\\:col-span-8').first();

    const configBox = await configPanel.boundingBox();
    const evalBox = await evalPanel.boundingBox();

    console.log('Mobile Config panel:', configBox);
    console.log('Mobile Eval panel:', evalBox);

    // Config panel should be above evaluation panel
    expect(configBox!.y).toBeLessThan(evalBox!.y);
  });

  test('should have functional upload dropzone', async ({ page }) => {
    const dropzone = page.locator('[role="button"][aria-label="Upload resume dropzone"]');
    await expect(dropzone).toBeVisible();
  });

  test('should show empty state', async ({ page }) => {
    await expect(page.locator('text=No Screening Results')).toBeVisible();
  });
});