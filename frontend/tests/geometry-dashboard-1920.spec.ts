import { test, expect } from '@playwright/test';

test.describe('Dashboard - 1920x1080 Geometry Audit', () => {
  test.use({ viewport: { width: 1920, height: 1080 } });

  test.beforeEach(async ({ page }) => {
    await page.goto('http://localhost:5173/dashboard');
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

    const main = page.locator('main.flex-1.overflow-y-auto');
    const mainBox = await main.boundingBox();
    console.log('=== MAIN CANVAS ===');
    console.log('main canvas:', mainBox);

    const pageHeader = page.locator('text=Overview').locator('..');
    const pageHeaderBox = await pageHeader.boundingBox();
    console.log('=== PAGE HEADER ===');
    console.log('page header:', pageHeaderBox);

    const metricsGrid = page.locator('[data-testid="metrics-grid"]');
    const metricsGridBox = await metricsGrid.boundingBox();
    console.log('=== METRICS GRID ===');
    console.log('metrics grid:', metricsGridBox);

    // Individual metric cards
    const totalCard = page.locator('text=Total Screened').locator('..');
    const totalCardBox = await totalCard.boundingBox();
    console.log('=== TOTAL SCREENED CARD ===');
    console.log('total screened card:', totalCardBox);

    const avgCard = page.locator('text=Avg Confidence').locator('..');
    const avgCardBox = await avgCard.boundingBox();
    console.log('=== AVG CONFIDENCE CARD ===');
    console.log('avg confidence card:', avgCardBox);

    const topCatCard = page.locator('text=Top Category').locator('..');
    const topCatCardBox = await topCatCard.boundingBox();
    console.log('=== TOP CATEGORY CARD ===');
    console.log('top category card:', topCatCardBox);

    const successCard = page.locator('text=Successful Matches').locator('..');
    const successCardBox = await successCard.boundingBox();
    console.log('=== SUCCESSFUL MATCHES CARD ===');
    console.log('successful matches card:', successCardBox);

    // Analytics grid
    const catDistCard = page.locator('text=Category Distribution').locator('..');
    const catDistCardBox = await catDistCard.boundingBox();
    console.log('=== CATEGORY DISTRIBUTION CARD ===');
    console.log('category distribution card:', catDistCardBox);

    const topSkillsCard = page.locator('text=Top Detected Skills').locator('..');
    const topSkillsCardBox = await topSkillsCard.boundingBox();
    console.log('=== TOP DETECTED SKILLS CARD ===');
    console.log('top detected skills card:', topSkillsCardBox);

    // Recent screenings
    const recentCard = page.locator('text=Recent Screenings').locator('..');
    const recentCardBox = await recentCard.boundingBox();
    console.log('=== RECENT SCREENINGS CARD ===');
    console.log('recent screenings card:', recentCardBox);

    const recentHeader = page.locator('text=Recent Screenings').locator('..');
    const recentHeaderBox = await recentHeader.boundingBox();
    console.log('=== RECENT SCREENINGS HEADER ===');
    console.log('recent screenings header:', recentHeaderBox);

    const recentRows = page.locator('.divide-y >> .flex.flex-col.sm\\:flex-row');
    const firstRowBox = await recentRows.first().boundingBox();
    console.log('=== FIRST RECENT SCREENING ROW ===');
    console.log('first row:', firstRowBox);

    expect(viewport?.width).toBe(1920);
    expect(viewport?.height).toBe(1080);
    expect(navBox?.width).toBe(72);
    expect(headerBox?.height).toBe(64);
  });
});