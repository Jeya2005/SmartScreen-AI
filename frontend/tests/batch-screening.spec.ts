import { test, expect } from '@playwright/test';

test.describe('Batch Screening Page', () => {
  test.use({ viewport: { width: 1920, height: 1080 } });

  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173/batch-screen');
    await page.waitForLoadState('networkidle');
  });

  test('should load the page with correct structure', async ({ page }) => {
    // Check navigation rail
    const navRail = page.locator('nav[aria-label="Main navigation"]');
    await expect(navRail).toBeVisible();

    // Check top header
    const topHeader = page.locator('header[role="banner"]');
    await expect(topHeader).toBeVisible();

    // Check main content - the content area
    const mainContent = page.locator('aside:has-text("Batch Configuration")').locator('..');
    await expect(mainContent).toBeVisible();

    // Check batch configuration panel
    const configPanel = page.locator('aside:has-text("Batch Configuration")');
    await expect(configPanel).toBeVisible();

    // Check results panel
    const resultsPanel = page.locator('section:has-text("Batch Results")');
    await expect(resultsPanel).toBeVisible();
  });

  test('should have correct navigation items', async ({ page }) => {
    const navItems = [
      { id: 'dashboard', icon: 'dashboard' },
      { id: 'single-screen', icon: 'description' },
      { id: 'batch-screen', icon: 'layers' },
      { id: 'settings', icon: 'settings' },
    ];

    for (const item of navItems) {
      const btn = page.locator(`nav[aria-label="Main navigation"] button[title="${item.id === 'dashboard' ? 'Dashboard' : item.id === 'single-screen' ? 'Single Screen' : item.id === 'batch-screen' ? 'Batch Screen' : 'Settings'}"]`);
      await expect(btn).toBeVisible();
    }

    // Check batch screen is active
    const activeBtn = page.locator('nav[aria-label="Main navigation"] button[aria-current="page"]');
    await expect(activeBtn).toBeVisible();
  });

  test('should have input format selector', async ({ page }) => {
    const multiFileBtn = page.locator('button:has-text("Multi-file")');
    const zipBtn = page.locator('button:has-text("ZIP Archive")');
    await expect(multiFileBtn).toBeVisible();
    await expect(zipBtn).toBeVisible();
    await expect(multiFileBtn).toHaveAttribute('aria-pressed', 'true');
  });

  test('should have upload dropzone', async ({ page }) => {
    const dropzone = page.locator('[role="button"][aria-label="Upload resumes dropzone"]');
    await expect(dropzone).toBeVisible();
    await expect(page.locator('text=Drag & Drop files')).toBeVisible();
    await expect(page.locator('text=or click to browse from local drive')).toBeVisible();
    await expect(page.locator('text=PDF')).toBeVisible();
    await expect(page.locator('text=DOCX')).toBeVisible();
    await expect(page.locator('text=TXT')).toBeVisible();
  });

  test('should have job description section', async ({ page }) => {
    await expect(page.locator('text=Target Job Description (JD)')).toBeVisible();
    const textarea = page.locator('textarea[placeholder*="job description"]');
    await expect(textarea).toBeVisible();
  });

  test('should have screen all candidates button', async ({ page }) => {
    const btn = page.locator('button:has-text("Screen All Candidates")');
    await expect(btn).toBeVisible();
    await expect(btn).toBeDisabled();
  });

  test('should have results toolbar', async ({ page }) => {
    await expect(page.locator('text=Batch Results')).toBeVisible();
    await expect(page.locator('text=0 Scored')).toBeVisible();
    await expect(page.locator('button[aria-label="Table View"]')).toBeVisible();
    await expect(page.locator('button[aria-label="Grid View"]')).toBeVisible();
    await expect(page.locator('select[aria-label="Sort results"]')).toBeVisible();
    await expect(page.locator('button:has-text("Export CSV")')).toBeVisible();
  });

  test('should show empty state when no results', async ({ page }) => {
    await expect(page.locator('text=No Results Yet')).toBeVisible();
    await expect(page.locator('text=Configure your batch screening parameters')).toBeVisible();
  });

  test('should measure layout dimensions', async ({ page }) => {
    // Measure navigation rail width
    const navRail = page.locator('nav[aria-label="Main navigation"]');
    const navBox = await navRail.boundingBox();
    console.log('Navigation rail:', navBox);

    // Measure header height
    const header = page.locator('header[role="banner"]');
    const headerBox = await header.boundingBox();
    console.log('Header:', headerBox);

    // Measure config panel
    const configPanel = page.locator('aside:has-text("Batch Configuration")');
    const configBox = await configPanel.boundingBox();
    console.log('Config panel:', configBox);

    // Measure results panel
    const resultsPanel = page.locator('section:has-text("Batch Results")');
    const resultsBox = await resultsPanel.boundingBox();
    console.log('Results panel:', resultsBox);

    // Measure viewport
    const viewport = page.viewportSize();
    console.log('Viewport:', viewport);
  });
});