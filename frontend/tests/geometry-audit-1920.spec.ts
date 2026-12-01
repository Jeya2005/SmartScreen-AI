import { test, expect } from '@playwright/test';

test.describe('Batch Screening - 1920x1080 Geometry Audit', () => {
  test.use({ viewport: { width: 1920, height: 1080 } });

  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173/batch-screen');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(500);
  });

  test('measure all DOM geometry at 1920x1080', async ({ page }) => {
    // Viewport
    const viewport = page.viewportSize();
    console.log('=== VIEWPORT ===');
    console.log('viewport:', viewport);

    // Navigation Rail
    const navRail = page.locator('nav[aria-label="Main navigation"]');
    const navBox = await navRail.boundingBox();
    console.log('=== NAVIGATION RAIL ===');
    console.log('navigation rail:', navBox);

    // Header
    const header = page.locator('header[role="banner"]');
    const headerBox = await header.boundingBox();
    console.log('=== HEADER ===');
    console.log('header:', headerBox);

    // Workspace (main content area)
    const main = page.locator('main.flex-1');
    const mainBox = await main.boundingBox();
    console.log('=== WORKSPACE ===');
    console.log('workspace:', mainBox);

    // Config Panel
    const configPanel = page.locator('aside:has-text("Batch Configuration")');
    const configBox = await configPanel.boundingBox();
    console.log('=== CONFIG PANEL ===');
    console.log('config panel:', configBox);

    // Config Header
    const configHeader = page.locator('aside:has-text("Batch Configuration") >> .panel-header');
    const configHeaderBox = await configHeader.boundingBox();
    console.log('=== CONFIG HEADER ===');
    console.log('config header:', configHeaderBox);

    // Config Body
    const configBody = page.locator('aside:has-text("Batch Configuration") >> .panel-body');
    const configBodyBox = await configBody.boundingBox();
    const configBodyScroll = await configBody.evaluate(el => ({ clientHeight: el.clientHeight, scrollHeight: el.scrollHeight }));
    console.log('=== CONFIG BODY ===');
    console.log('config body:', configBodyBox);
    console.log('config body scroll:', configBodyScroll);

    // Upload Zone
    const uploadZone = page.locator('[role="button"][aria-label="Upload resumes dropzone"]');
    const uploadBox = await uploadZone.boundingBox();
    console.log('=== UPLOAD ZONE ===');
    console.log('upload zone:', uploadBox);

    // Job Description
    const jdSection = page.locator('textarea[placeholder*="job description"]').locator('..');
    const jdBox = await jdSection.boundingBox();
    console.log('=== JOB DESCRIPTION ===');
    console.log('jd section:', jdBox);

    // Config Footer
    const configFooter = page.locator('aside:has-text("Batch Configuration") >> .panel-footer');
    const configFooterBox = await configFooter.boundingBox();
    console.log('=== CONFIG FOOTER ===');
    console.log('config footer:', configFooterBox);

    // Screen All Button
    const screenBtn = page.locator('button:has-text("Screen All Candidates")');
    const screenBtnBox = await screenBtn.boundingBox();
    console.log('=== SCREEN ALL BUTTON ===');
    console.log('screen button:', screenBtnBox);

    // Results Panel
    const resultsPanel = page.locator('section:has-text("Batch Results")');
    const resultsBox = await resultsPanel.boundingBox();
    console.log('=== RESULTS PANEL ===');
    console.log('results panel:', resultsBox);

    // Results Header (toolbar header area)
    const resultsHeader = page.locator('section:has-text("Batch Results") >> div:has-text("Batch Results")').first();
    const resultsHeaderBox = await resultsHeader.boundingBox();
    console.log('=== RESULTS HEADER ===');
    console.log('results header:', resultsHeaderBox);

    // Results Toolbar
    const resultsToolbar = page.locator('section:has-text("Batch Results") >> div.bg-surface-container\\/60').first();
    const resultsToolbarBox = await resultsToolbar.boundingBox();
    console.log('=== RESULTS TOOLBAR ===');
    console.log('results toolbar:', resultsToolbarBox);

    // Results Content
    const resultsContent = page.locator('section:has-text("Batch Results") >> .flex-1.overflow-auto').first();
    const resultsContentBox = await resultsContent.boundingBox();
    const resultsContentScroll = await resultsContent.evaluate(el => ({ clientHeight: el.clientHeight, scrollHeight: el.scrollHeight }));
    console.log('=== RESULTS CONTENT ===');
    console.log('results content:', resultsContentBox);
    console.log('results content scroll:', resultsContentScroll);

    // Results Table (only exists when there are results)
    const resultsTable = page.locator('section:has-text("Batch Results") >> table');
    const hasTable = await resultsTable.count() > 0;
    if (hasTable) {
      const resultsTableBox = await resultsTable.boundingBox();
      console.log('=== RESULTS TABLE ===');
      console.log('results table:', resultsTableBox);

      // Table Header
      const tableHeader = page.locator('section:has-text("Batch Results") >> thead');
      const tableHeaderBox = await tableHeader.boundingBox();
      console.log('=== TABLE HEADER ===');
      console.log('table header:', tableHeaderBox);

      // Table Rows (measure first row if exists)
      const firstRow = page.locator('section:has-text("Batch Results") >> tbody >> tr').first();
      const rowBox = await firstRow.boundingBox();
      console.log('=== FIRST TABLE ROW ===');
      console.log('first row:', rowBox);

      // Column widths
      const ths = page.locator('section:has-text("Batch Results") >> thead >> th');
      const colCount = await ths.count();
      for (let i = 0; i < colCount; i++) {
        const th = ths.nth(i);
        const thBox = await th.boundingBox();
        const thText = await th.textContent();
        console.log(`Column ${i} (${thText?.trim()}):`, thBox);
      }
    } else {
      console.log('=== RESULTS TABLE ===');
      console.log('results table: NOT PRESENT (empty state)');
    }

    // Empty state (when no results)
    const emptyState = page.locator('text=No Results Yet').locator('..');
    const emptyStateBox = await emptyState.boundingBox();
    console.log('=== EMPTY STATE ===');
    console.log('empty state container:', emptyStateBox);

    // Assert basic expectations
    expect(viewport?.width).toBe(1920);
    expect(viewport?.height).toBe(1080);
    expect(navBox?.width).toBe(72);
    expect(headerBox?.height).toBe(64);
    expect(configBox).toBeTruthy();
    expect(resultsBox).toBeTruthy();
    expect(screenBtnBox).toBeTruthy();
  });
});