import { test, expect } from '@playwright/test';

test.describe('Batch Screening Page - Mobile', () => {
  test.use({ viewport: { width: 375, height: 667 } });

  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173/batch-screen');
    await page.waitForLoadState('networkidle');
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
    const configPanel = page.locator('aside:has-text("Batch Configuration")');
    const resultsPanel = page.locator('section:has-text("Batch Results")');

    const configBox = await configPanel.boundingBox();
    const resultsBox = await resultsPanel.boundingBox();

    console.log('Mobile Config panel:', configBox);
    console.log('Mobile Results panel:', resultsBox);

    // Config panel should be above results panel
    expect(configBox!.y).toBeLessThan(resultsBox!.y);
  });

  test('should have functional upload dropzone', async ({ page }) => {
    const dropzone = page.locator('[role="button"][aria-label="Upload resumes dropzone"]');
    await expect(dropzone).toBeVisible();
  });

  test('should show empty state', async ({ page }) => {
    await expect(page.locator('text=No Results Yet')).toBeVisible();
  });
});