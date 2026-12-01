import { test, expect } from '@playwright/test';

test.describe('Single Screening - 1920x1080 Geometry Audit', () => {
  test.use({ viewport: { width: 1920, height: 1080 } });

  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173/single-screen');
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(500);
  });

  test('measure all DOM geometry at 1920x1080', async ({ page }) => {
    const viewport = page.viewportSize();
    console.log('=== VIEWPORT ===');
    console.log('viewport:', viewport);

    const navRail = page.locator('nav[aria-label="Main navigation"]');
    const navBox = await navRail.boundingBox();
    console.log('=== NAVIGATION RAIL ===');
    console.log('navigation rail:', navBox);

    const header = page.locator('header[role="banner"]');
    const headerBox = await header.boundingBox();
    console.log('=== HEADER ===');
    console.log('header:', headerBox);

    const main = page.locator('main');
    const mainBox = await main.boundingBox();
    console.log('=== WORKSPACE ===');
    console.log('workspace:', mainBox);

    // Config panel - the left grid column (now first child after header)
    const configPanel = page.locator('main >> .grid >> .sticky.top-20').first();
    const configBox = await configPanel.boundingBox();
    console.log('=== CONFIG PANEL ===');
    console.log('config panel:', configBox);

    // Config header
    const configHeader = configPanel.locator(':has-text("Inference Config")').first();
    const configHeaderBox = await configHeader.boundingBox();
    console.log('=== CONFIG HEADER ===');
    console.log('config header:', configHeaderBox);

    // Upload zone
    const uploadZone = page.locator('[role="button"][aria-label="Upload resume dropzone"]');
    const uploadBox = await uploadZone.boundingBox();
    console.log('=== UPLOAD ZONE ===');
    console.log('upload zone:', uploadBox);

    // Job description
    const jdSection = page.locator('textarea[placeholder*="job description"]').locator('..');
    const jdBox = await jdSection.boundingBox();
    console.log('=== JOB DESCRIPTION ===');
    console.log('jd section:', jdBox);

    // Screen button
    const screenBtn = page.locator('button:has-text("Screen Resume")');
    const screenBtnBox = await screenBtn.boundingBox();
    console.log('=== SCREEN RESUME BUTTON ===');
    console.log('screen button:', screenBtnBox);

    // Evaluation panel - right side
    const evaluationPanel = page.locator('main >> .grid >> .lg\\:col-span-8').first();
    const evalBox = await evaluationPanel.boundingBox();
    console.log('=== EVALUATION PANEL (EMPTY) ===');
    console.log('evaluation panel:', evalBox);

    expect(viewport?.width).toBe(1920);
    expect(viewport?.height).toBe(1080);
    expect(navBox?.width).toBe(72);
    expect(headerBox?.height).toBe(64);
    expect(configBox).toBeTruthy();
    expect(evalBox).toBeTruthy();
  });
});