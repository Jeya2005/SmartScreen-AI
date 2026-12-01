import { test, expect } from '@playwright/test';

test.describe('Batch Screening - Quick Functional Test', () => {
  test.use({ viewport: { width: 1920, height: 1080 } });

  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173/batch-screen');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(500);
  });

  test('UI interactions work', async ({ page }) => {
    // Test input format toggle
    const zipBtn = page.locator('button:has-text("ZIP Archive")');
    await zipBtn.click();
    await expect(zipBtn).toHaveAttribute('aria-pressed', 'true');
    
    const multiBtn = page.locator('button:has-text("Multi-file")');
    await multiBtn.click();
    await expect(multiBtn).toHaveAttribute('aria-pressed', 'true');

    // Test JD input
    await page.fill('textarea[placeholder*="job description"]', 'Test JD content');
    await expect(page.locator('textarea[placeholder*="job description"]')).toHaveValue('Test JD content');

    // Test sort dropdown
    const sortSelect = page.locator('select[aria-label="Sort results"]');
    await sortSelect.selectOption('jd_match_score');
    await sortSelect.selectOption('name');
    await sortSelect.selectOption('rank');

    // Test view toggle
    await page.click('button[aria-label="Grid View"]');
    await page.click('button[aria-label="Table View"]');

    // Test export button (should not error)
    const exportBtn = page.locator('button:has-text("Export CSV")');
    await expect(exportBtn).toBeVisible();
  });

  test('upload zone accepts files', async ({ page }) => {
    const fileChooserPromise = page.waitForEvent('filechooser');
    const dropzone = page.locator('[role="button"][aria-label="Upload resumes dropzone"]');
    await dropzone.click();
    const fileChooser = await fileChooserPromise;
    await fileChooser.setFiles({
      name: 'test.txt',
      mimeType: 'text/plain',
      buffer: Buffer.from('Test resume content')
    });
    
    await page.waitForTimeout(500);
    await expect(page.locator('text=test.txt')).toBeVisible({ timeout: 5000 });
  });

  test('no console errors', async ({ page }) => {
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