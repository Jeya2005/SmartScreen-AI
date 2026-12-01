import { test, expect } from '@playwright/test';

test.describe('Single Screening Page', () => {
  test.use({ viewport: { width: 1920, height: 1080 } });

  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173/single-screen');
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

    // Check main content (first main element)
    const main = page.locator('main.flex-1.overflow-y-auto').first();
    await expect(main).toBeVisible();

    // Verify no telemetry bar (no secondary top bar)
    await expect(page.locator('text=AI Screening Engine Active')).not.toBeVisible();
    await expect(page.locator('text=ATS Compliant')).not.toBeVisible();
    await expect(page.locator('text=EEO Anonymized')).not.toBeVisible();

    // Check left config panel - should be immediately below TopHeader
    const configPanel = page.locator(':has-text("Inference Config")').first();
    await expect(configPanel).toBeVisible();

    // Check right evaluation panel (empty state initially)
    const evaluationPanel = page.locator(':has-text("No Screening Results")').first();
    await expect(evaluationPanel).toBeVisible();
  });

  test('should have correct navigation active state', async ({ page }) => {
    const activeNav = page.locator('nav[aria-label="Main navigation"] button[aria-current="page"]');
    await expect(activeNav).toBeVisible();
    // Single Screen should be active
    await expect(page.locator('nav[aria-label="Main navigation"] button[title="Single Screen"]')).toHaveAttribute('aria-current', 'page');
  });

  test('should NOT have telemetry bar (no secondary top bar)', async ({ page }) => {
    await expect(page.locator('text=AI Screening Engine Active')).not.toBeVisible();
    await expect(page.locator('text=ATS Compliant')).not.toBeVisible();
    await expect(page.locator('text=EEO Anonymized')).not.toBeVisible();
  });

  test('should have inference config panel with correct elements', async ({ page }) => {
    await expect(page.locator('text=Inference Config')).toBeVisible();
    await expect(page.locator('text=STEP 1 OF 2')).toBeVisible();
    await expect(page.locator('text=New Screening')).toBeVisible();
    await expect(page.locator('text=Upload a resume to begin real-time neural evaluation')).toBeVisible();
  });

  test('should have upload dropzone with correct elements', async ({ page }) => {
    const dropzone = page.locator('[role="button"][aria-label="Upload resume dropzone"]');
    await expect(dropzone).toBeVisible();
    await expect(page.locator('text=Drop candidate dossier')).toBeVisible();
    await expect(page.locator('text=Drag file directly or select via system dialog')).toBeVisible();
    await expect(page.locator('text=PDF')).toBeVisible();
    await expect(page.locator('text=DOCX')).toBeVisible();
    await expect(page.locator('text=TXT')).toBeVisible();
    await expect(page.locator('text=Max 16MB')).toBeVisible();
    await expect(page.locator('label:has-text("Browse Files")')).toBeVisible();
  });

  test('should have job description section', async ({ page }) => {
    await expect(page.locator('text=Target Job Description')).toBeVisible();
    await expect(page.locator('text=(Optional)')).toBeVisible();
    await expect(page.locator('text=Load Sample')).toBeVisible();
    const textarea = page.locator('textarea[placeholder*="job description"]');
    await expect(textarea).toBeVisible();
  });

  test('should have extraction options', async ({ page }) => {
    await expect(page.locator('text=Deep Parsing')).toBeVisible();
    await expect(page.locator('text=Bias Scrubber')).toBeVisible();
    const deepParsingCheckbox = page.locator('input[type="checkbox"]').first();
    const biasScrubberCheckbox = page.locator('input[type="checkbox"]').last();
    await expect(deepParsingCheckbox).toBeChecked();
    await expect(biasScrubberCheckbox).toBeChecked();
  });

  test('should have screen resume button', async ({ page }) => {
    const btn = page.locator('button:has-text("Screen Resume")');
    await expect(btn).toBeVisible();
    await expect(btn).toBeDisabled();
  });

  test('should show latency info', async ({ page }) => {
    await expect(page.locator('text=Est. Latency: ~1.2s')).toBeVisible();
    await expect(page.locator('text=Zero Prompt Retention')).toBeVisible();
  });

  test('should show empty state when no results', async ({ page }) => {
    await expect(page.locator('text=No Screening Results')).toBeVisible();
    await expect(page.locator('text=Upload a resume and click')).toBeVisible();
  });
});