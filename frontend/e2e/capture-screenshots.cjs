const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

async function captureScreenshots() {
  const browser = await chromium.launch({ headless: false });
  const context = await browser.newContext({
    viewport: { width: 390, height: 844 },
    deviceScaleFactor: 3,
    isMobile: true,
    hasTouch: true,
  });
  const page = await context.newPage();

  // Create screenshots directory
  const screenshotsDir = path.join(__dirname, 'screenshots-round2');
  if (!fs.existsSync(screenshotsDir)) {
    fs.mkdirSync(screenshotsDir, { recursive: true });
  }

  console.log('📸 Capturing Welcome screen...');
  await page.goto('http://localhost:8000/', { waitUntil: 'networkidle' });
  await page.waitForTimeout(1000);
  await page.screenshot({ path: path.join(screenshotsDir, 'welcome.png'), fullPage: false });
  console.log('✅ Welcome screen captured');

  console.log('📸 Capturing Quick Start screen...');
  await page.click('text=Get Started');
  await page.waitForSelector('input[name="display_name"]', { timeout: 10000 });
  await page.waitForTimeout(500);
  await page.screenshot({ path: path.join(screenshotsDir, 'quick-start.png'), fullPage: false });
  console.log('✅ Quick Start screen captured');

  console.log('📸 Capturing Device Secret screen...');
  // Go back to welcome screen first
  await page.goto('http://localhost:8000/', { waitUntil: 'networkidle' });
  await page.waitForTimeout(500);
  await page.click('text=I already have a device secret');
  await page.waitForSelector('label:has-text("Your key")', { timeout: 10000 });
  await page.waitForTimeout(500);
  await page.screenshot({ path: path.join(screenshotsDir, 'device-secret.png'), fullPage: false });
  console.log('✅ Device Secret screen captured');

  // Create a test user and go through onboarding to reach swipe
  console.log('📸 Creating test user for swipe screen...');
  await page.goto('http://localhost:8000/', { waitUntil: 'networkidle' });
  await page.click('text=Get Started');
  await page.waitForSelector('input[name="display_name"]', { timeout: 10000 });

  // Fill quick start form with unique name
  const uniqueName = 'TestUser' + Date.now();
  await page.fill('input[name="display_name"]', uniqueName);
  await page.selectOption('select[name="gender"]', 'woman');
  await page.fill('input[name="age"]', '25');
  await page.fill('input[name="city"]', 'San Francisco');
  await page.fill('input[name="invite_code"]', 'dev-invite-123');
  // Check the "I am 18+" checkbox
  await page.check('input[name="confirmed_adult"]');
  await page.click('button:has-text("Create Account")');
  console.log('Clicked Create Account');
  await page.waitForLoadState('networkidle');
  await page.waitForTimeout(3000);

  // Wait for QuickStartResult screen and click Continue to Onboarding
  await page.waitForSelector('#quickStartResultScreen', { state: 'visible', timeout: 20000 });
  await page.waitForSelector('text=Continue to Onboarding', { timeout: 15000 });
  await page.click('text=Continue to Onboarding');
  console.log('Clicked Continue to Onboarding');
  await page.waitForTimeout(2000);

  // Complete onboarding steps
  // Step 1: About
  await page.waitForSelector('#firstName', { state: 'visible', timeout: 20000 });
  await page.fill('#firstName', uniqueName);
  await page.fill('#bio', 'Test bio for screenshots');
  await page.click('button:has-text("Next")');
  await page.waitForTimeout(500);

  // Step 2: Photos - skip
  await page.waitForSelector('h2.onboarding-title:has-text("Photos")', { state: 'visible', timeout: 10000 });
  await page.click('button:has-text("Next")');
  await page.waitForTimeout(500);

  // Step 3: Tastes - add one taste
  await page.waitForSelector('h2.onboarding-title:has-text("Your Tastes")', { state: 'visible', timeout: 10000 });
  await page.waitForSelector('.taste-input-field[data-category="music"]', { state: 'visible', timeout: 10000 });
  await page.fill('.taste-input-field[data-category="music"]', 'Radiohead');
  await page.selectOption('.weight-select[data-category="music"]', '5');
  await page.press('.taste-input-field[data-category="music"]', 'Enter');
  await page.waitForTimeout(500);
  await page.click('button:has-text("Next")');
  await page.waitForTimeout(500);

  // Step 4: Emotional - skip
  await page.waitForSelector('h2.onboarding-title:has-text("What Helps You")', { state: 'visible', timeout: 10000 });
  await page.click('button:has-text("Finish")');
  await page.waitForSelector('#swipeScreen', { state: 'visible', timeout: 20000 });
  await page.waitForTimeout(2000);

  // Wait for onboarding to complete and reach swipe
  await page.waitForSelector('.swipe-card', { timeout: 60000 });
  await page.waitForTimeout(1000);

  console.log('📸 Capturing Swipe screen (mid-drag simulation)...');
  // Start a drag to capture mid-drag state
  const card = await page.locator('.swipe-card').first();
  const box = await card.boundingBox();
  if (box) {
    await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
    await page.mouse.down();
    await page.mouse.move(box.x + box.width / 2 + 100, box.y + box.height / 2, { steps: 5 });
    await page.waitForTimeout(200);
    await page.screenshot({ path: path.join(screenshotsDir, 'swipe-mid-drag.png'), fullPage: false });
    await page.mouse.up();
    console.log('✅ Swipe mid-drag captured');
  }

  console.log('📸 Capturing Matches screen...');
  await page.click('button[data-screen="matches"]');
  await page.waitForSelector('#matchesScreen', { state: 'visible', timeout: 10000 });
  await page.waitForTimeout(1000);
  await page.screenshot({ path: path.join(screenshotsDir, 'matches.png'), fullPage: false });
  console.log('✅ Matches screen captured');

  console.log('📸 Capturing Profile screen...');
  await page.click('button[data-screen="profile"]');
  await page.waitForSelector('#profileScreen', { state: 'visible', timeout: 10000 });
  await page.waitForTimeout(1000);
  await page.screenshot({ path: path.join(screenshotsDir, 'profile.png'), fullPage: false });
  console.log('✅ Profile screen captured');

  console.log('📸 Capturing Settings screen...');
  await page.click('#btnSettings');
  await page.waitForSelector('#settingsScreen', { state: 'visible', timeout: 10000 });
  await page.waitForTimeout(1000);
  await page.screenshot({ path: path.join(screenshotsDir, 'settings.png'), fullPage: false });
  console.log('✅ Settings screen captured');

  await browser.close();
  console.log('\n🎉 All screenshots captured to:', screenshotsDir);
}

captureScreenshots().catch(console.error);