import { test, expect } from '@playwright/test';

test.describe('Dashboard Page', () => {
  test.use({ viewport: { width: 1920, height: 1080 } });

  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173/dashboard');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(500);
  });

  test('should load the page with correct structure', async ({ page }) => {
    // Check navigation rail
    const navRail = page.locator('nav[aria-label="Main navigation"]');
    await expect(navRail).toBeVisible();

    // Check top header
    const topHeader = page.locator('header[role="banner"]');
    await expect(topHeader).toBeVisible();

    // Check main content - use the inner main (second one)
    const main = page.locator('main.flex-1.overflow-y-auto');
    await expect(main).toBeVisible();

    // Check page header
    await expect(page.locator('text=Overview')).toBeVisible();
    await expect(page.locator('text=Real-time AI screening metrics and batch performance.')).toBeVisible();
  });

  test('should have correct navigation active state', async ({ page }) => {
    const activeNav = page.locator('nav[aria-label="Main navigation"] button[aria-current="page"]');
    await expect(activeNav).toBeVisible();
    // Dashboard should be active
    await expect(page.locator('nav[aria-label="Main navigation"] button[title="Dashboard"]')).toHaveAttribute('aria-current', 'page');
  });

  test('should have header with action buttons', async ({ page }) => {
    await expect(page.locator('header[role="banner"]')).toBeVisible();
    // Check for the action buttons
    await expect(page.locator('button:has-text("Add Candidate")')).toBeVisible();
    // Check for dark mode button (icon)
    await expect(page.locator('button:has(span.material-symbols-outlined)').first()).toBeVisible();
    // Check for notifications button
    await expect(page.locator('button:has(span.material-symbols-outlined)').nth(1)).toBeVisible();
  });

  test('should have four metric cards', async ({ page }) => {
    // Check for the four specific metric card labels
    await expect(page.locator('text=Total Screened')).toBeVisible();
    await expect(page.locator('text=Avg Confidence')).toBeVisible();
    await expect(page.locator('text=Top Category')).toBeVisible();
    await expect(page.locator('text=Successful Matches')).toBeVisible();
  });

  test('should have metric cards with values and trends', async ({ page }) => {
    // Use the metrics-grid section to find cards reliably
    const metricsGrid = page.locator('[data-testid="metrics-grid"]');
    await expect(metricsGrid).toBeVisible();

    // Helper to get the card container by label and find its value
    const getCardValue = async (label: string) => {
      const labelLocator = metricsGrid.locator(`text=${label}`);
      // The card structure: label span -> parent div -> card div -> value span
      const cardContainer = labelLocator.locator('xpath=ancestor::div[contains(@class, "bg-surface-container-low")][1]');
      return cardContainer.locator('.font-metric-xl, .font-headline-sm').first();
    };

    // Total Screened card - check it has a value
    await expect(await getCardValue('Total Screened')).toBeVisible();

    // Avg Confidence card
    await expect(await getCardValue('Avg Confidence')).toBeVisible();

    // Top Category card
    await expect(await getCardValue('Top Category')).toBeVisible();

    // Successful Matches card
    await expect(await getCardValue('Successful Matches')).toBeVisible();
  });

  test('should have Category Distribution card with progress bars', async ({ page }) => {
    await expect(page.locator('text=Category Distribution')).toBeVisible();
    // Check for progress bar elements directly
    await expect(page.locator('.bg-gradient-to-r.h-full.rounded-full').first()).toBeVisible();
  });

  test('should have Top Detected Skills card with skill badges', async ({ page }) => {
    await expect(page.locator('text=Top Detected Skills')).toBeVisible();
    // Check for skill badges
    const skillBadges = page.locator('text=Top Detected Skills').locator('..').locator('..').locator('span').filter({ hasText: /^\d+$/ }).first();
    await expect(skillBadges).toBeVisible();
  });

  test('should have Recent Screenings section with rows', async ({ page }) => {
    await expect(page.locator('text=Recent Screenings')).toBeVisible();
    await expect(page.locator('text=View All')).toBeVisible();

    // Check screening rows exist
    const screeningRows = page.locator('.divide-y >> .flex.flex-col.sm\\:flex-row');
    await expect(screeningRows.first()).toBeVisible();
  });

  test('should have no console errors', async ({ page }) => {
    const errors: string[] = [];
    page.on('console', msg => {
      if (msg.type() === 'error') {
        errors.push(msg.text());
      }
    });
    
    await page.waitForTimeout(1000);
    expect(errors).toHaveLength(0);
  });
});