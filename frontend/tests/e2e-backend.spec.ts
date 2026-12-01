import { test, expect } from '@playwright/test';
import * as fs from 'fs';
import * as path from 'path';

test.describe.configure({ retries: 0 });

test.describe('Batch Screening - 1920x1080 with Results', () => {
  test.use({ viewport: { width: 1920, height: 1080 } });

  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173/batch-screen');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(500);
  });

  test('full flow with backend - multi-file upload and results', async ({ page }) => {
    // Skip mobile projects - this test is designed for desktop
    const projectName = test.info().project.name;
    if (projectName.includes('Mobile')) {
      test.skip(true, 'Test skipped on mobile project');
    }

    // Find test resume files in uploads directory
    const testFilesDir = path.resolve('D:/SmartScreen AI/uploads');
    const files = fs.readdirSync(testFilesDir).filter(f => f.endsWith('.pdf') || f.endsWith('.docx') || f.endsWith('.txt'));
    
    if (files.length === 0) {
      console.log('No test files found in uploads');
      return;
    }

    // Use first 3 files for testing
    const testFiles = files.slice(0, 3).map(f => path.join(testFilesDir, f));
    console.log('Test files:', testFiles);

    // Upload files via file chooser (input is hidden with opacity-0)
    const fileChooserPromise = page.waitForEvent('filechooser');
    const dropzone = page.locator('[role="button"][aria-label="Upload resumes dropzone"]');
    await dropzone.click();
    const fileChooser = await fileChooserPromise;
    await fileChooser.setFiles(testFiles);
    await page.waitForTimeout(1000);

    // Verify files appear in list
    await expect(page.locator('text=' + path.basename(testFiles[0]))).toBeVisible({ timeout: 5000 });
    await expect(page.locator('text=' + path.basename(testFiles[1]))).toBeVisible({ timeout: 5000 });
    await expect(page.locator('text=' + path.basename(testFiles[2]))).toBeVisible({ timeout: 5000 });

    // Enter job description
    const jdText = `Senior Frontend Engineer
We are looking for a Senior Frontend Engineer with 5+ years of experience in React, TypeScript, and modern frontend development.
Required skills:
- React 18+
- TypeScript
- Redux or Zustand
- CSS-in-JS (styled-components, emotion)
- Testing (Jest, React Testing Library)
- CI/CD pipelines
- Performance optimization
- Accessibility (WCAG 2.1)

Responsibilities:
- Lead frontend architecture decisions
- Mentor junior developers
- Collaborate with design and backend teams
- Build scalable, maintainable UI components`;

    await page.fill('textarea[placeholder*="job description"]', jdText);

    // Click Screen All Candidates
    const screenBtn = page.locator('button:has-text("Screen All Candidates")');
    await expect(screenBtn).toBeEnabled();
    await screenBtn.click();

    // Wait for processing
    await page.waitForTimeout(2000);
    
    // Check for loading state
    const loadingBtn = page.locator('button:has-text("Screen All Candidates") >> svg.animate-spin');
    await expect(loadingBtn).toBeVisible({ timeout: 5000 });

    // Wait for results (max 60 seconds for 3 files)
    await page.waitForSelector('section:has-text("Batch Results") >> table', { timeout: 60000 });

    // Verify results table appears
    const resultsTable = page.locator('section:has-text("Batch Results") >> table');
    await expect(resultsTable).toBeVisible();

    // Measure results table geometry
    const resultsTableBox = await resultsTable.boundingBox();
    console.log('=== RESULTS TABLE (with data) ===');
    console.log('results table:', resultsTableBox);

    const tableHeader = page.locator('section:has-text("Batch Results") >> thead');
    const tableHeaderBox = await tableHeader.boundingBox();
    console.log('=== TABLE HEADER ===');
    console.log('table header:', tableHeaderBox);

    const rows = page.locator('section:has-text("Batch Results") >> tbody >> tr');
    const rowCount = await rows.count();
    console.log('Row count:', rowCount);

    if (rowCount > 0) {
      const firstRow = rows.first();
      const rowBox = await firstRow.boundingBox();
      console.log('=== FIRST TABLE ROW ===');
      console.log('first row:', rowBox);

      // Measure each cell in first row
      const cells = firstRow.locator('td');
      const cellCount = await cells.count();
      for (let i = 0; i < cellCount; i++) {
        const cell = cells.nth(i);
        const cellBox = await cell.boundingBox();
        const cellText = await cell.textContent();
        console.log(`Cell ${i}:`, cellBox, 'text:', cellText?.trim().substring(0, 50));
      }
    }

    // Column widths
    const ths = page.locator('section:has-text("Batch Results") >> thead >> th');
    const colCount = await ths.count();
    for (let i = 0; i < colCount; i++) {
      const th = ths.nth(i);
      const thBox = await th.boundingBox();
      const thText = await th.textContent();
      console.log(`Column ${i} (${thText?.trim()}):`, thBox);
    }

    // Test sorting
    const sortSelect = page.locator('select[aria-label="Sort results"]');
    await expect(sortSelect).toBeVisible();
    await sortSelect.selectOption('jd_match_score');
    await page.waitForTimeout(500);
    
    await sortSelect.selectOption('name');
    await page.waitForTimeout(500);
    
    await sortSelect.selectOption('rank');
    await page.waitForTimeout(500);

    // Test view toggle
    const gridBtn = page.locator('button[aria-label="Grid View"]');
    await gridBtn.click();
    await page.waitForTimeout(500);
    
    const tableBtn = page.locator('button[aria-label="Table View"]');
    await tableBtn.click();
    await page.waitForTimeout(500);

    // Test CSV export - skip on mobile viewport
    const viewport = page.viewportSize();
    if (viewport && viewport.width >= 1024) {
      const downloadPromise = page.waitForEvent('download');
      const exportBtn = page.locator('button:has-text("Export CSV")');
      await exportBtn.click();
      const download = await downloadPromise;
      console.log('Downloaded:', download.suggestedFilename());
      expect(download.suggestedFilename()).toMatch(/batch-screening-results.*\.csv/);
    }

    // Verify results toolbar shows scored count
    await expect(page.locator('text=/\\d+ Scored/')).toBeVisible();

    // Check for confidence bars and JD match scores
    await expect(page.locator('section:has-text("Batch Results") >> .confidence-bar').first()).toBeVisible();
    // JD match score is in td with percentage text
    await expect(page.locator('section:has-text("Batch Results") >> tbody >> tr >> td:has-text("%")').first()).toBeVisible();
  });
});