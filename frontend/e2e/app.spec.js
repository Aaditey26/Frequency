import { test, expect } from '@playwright/test';

const BASE_URL = 'http://localhost:8000';

async function waitForScreenReady(page, screenId) {
  await expect(page.locator(`#${screenId}`)).toBeVisible({ timeout: 10000 });
  // Also check the signal if available, but don't fail if it's not ready yet
  await page.waitForFunction(() => !window.__screenReady || window.__screenReady(), { timeout: 5000 }).catch(() => {});
}

// Capture console logs
function captureConsole(page) {
  page.on('console', msg => {
    if (msg.type() === 'error' || msg.type() === 'warning') {
      console.log(`[BROWSER ${msg.type().toUpperCase()}] ${msg.text()}`);
    } else {
      console.log(`[BROWSER ${msg.type().toUpperCase()}] ${msg.text()}`);
    }
  });
  page.on('pageerror', error => {
    console.log(`[BROWSER ERROR] ${error.message}`);
  });
}

async function getDeviceSecret(page) {
  return await page.evaluate(() => localStorage.getItem('device_secret'));
}


async function quickStartUser(page, displayName, age, city, gender, inviteCode = 'dev-invite-123') {
  await page.goto(BASE_URL);
  await waitForScreenReady(page, 'welcomeScreen');

  await page.click('button:has-text("Get Started")');
  await waitForScreenReady(page, 'quickStartScreen');

  await page.type('#displayName', displayName);
  await page.selectOption('#gender', gender);
  await page.type('#age', age.toString());
  if (city) {
    await page.type('#city', city);
  }
  await page.type('#inviteCode', inviteCode);
  await page.check('#confirmedAdult');

  await page.click('button:has-text("Create Account")');
  await page.waitForLoadState('networkidle');
  await waitForScreenReady(page, 'quickStartResultScreen');

  await page.click('button:has-text("Continue to Onboarding")');
  await waitForScreenReady(page, 'onboardingScreen');
  // Wait for onboarding step transition to complete
  await page.waitForTimeout(1000);

  return displayName;
}

async function completeOnboarding(page, userData) {
  // Step 1: About - wait for the firstName input to be visible (transition complete)
  await page.waitForSelector('#firstName', { state: 'visible', timeout: 20000 });
  await page.fill('#firstName', userData.firstName);
  await page.fill('#bio', userData.bio);
  await page.click('button:has-text("Next")');
  await page.waitForTimeout(500);

  // Step 2: Photos - skip for now
  await page.waitForSelector('h2.onboarding-title:has-text("Photos")', { state: 'visible', timeout: 10000 });
  await expect(page.locator('h2:has-text("Photos")')).toBeVisible();
  await page.click('button:has-text("Next")');
  await page.waitForTimeout(500);

  // Step 3: Tastes - wait for inputs to be ready
  await page.waitForSelector('h2.onboarding-title:has-text("Your Tastes")', { state: 'visible', timeout: 10000 });
  await expect(page.locator('h2:has-text("Your Tastes")')).toBeVisible();
  // Wait for first taste input to be visible
  await page.waitForSelector('.taste-input-field[data-category="music"]', { state: 'visible', timeout: 10000 });
  for (const taste of userData.tastes) {
    // Directly manipulate React state via page.evaluate
    await page.evaluate((t) => {
      // Find the input element
      const input = document.querySelector('.taste-input-field[data-category="' + t.category + '"]');
      if (!input) {
        console.log('[TEST] Input not found for category:', t.category);
        return;
      }
      // Set the value directly on the input
      input.value = t.name;
      // Dispatch input event to trigger React's onChange
      input.dispatchEvent(new Event('input', { bubbles: true }));

      // Find and set the select
      const select = document.querySelector('.weight-select[data-category="' + t.category + '"]');
      if (select) {
        select.value = t.weight.toString();
        select.dispatchEvent(new Event('change', { bubbles: true }));
      }

      // Now trigger the Enter keydown
      const event = new KeyboardEvent('keydown', { key: 'Enter', bubbles: true });
      input.dispatchEvent(event);
    }, taste);

    await page.waitForTimeout(500);
    // Debug: check if taste was added
    const formData = await page.evaluate(() => window.__formData || 'not available');
    console.log('[TEST] formData after adding taste:', JSON.stringify(formData));
  }
  await page.click('button:has-text("Next")');
  await page.waitForTimeout(500);

  // Step 4: Emotional (optional)
  await page.waitForSelector('h2.onboarding-title:has-text("What Helps You")', { state: 'visible', timeout: 10000 });
  await expect(page.locator('h2:has-text("What Helps You")')).toBeVisible();
  if (userData.easySituations?.length) {
    for (const situation of userData.easySituations) {
      await page.fill('#easyInput', situation);
      await page.keyboard.press('Enter');
      await page.waitForTimeout(200);
    }
  }
  if (userData.hardSituations?.length) {
    for (const hs of userData.hardSituations) {
      await page.click('#addHardBtn');
      await page.waitForTimeout(100);
      const hardInputs = page.locator('.hard-situation');
      const count = await hardInputs.count();
      const last = hardInputs.nth(count - 1);
      await last.locator('.hard-situation-input').fill(hs.situation);
      await last.locator('.hard-trait-input').fill(hs.trait.toString());
      await last.locator('.hard-helps-input').fill(hs.helps);
    }
  }
  await page.click('button:has-text("Finish")');
  await waitForScreenReady(page, 'swipeScreen');
}

async function swipeUntilMatch(page, direction = 'right', maxSwipes = 20) {
  for (let i = 0; i < maxSwipes; i++) {
    await page.waitForSelector('.swipe-card', { timeout: 10000 });
    const card = page.locator('.swipe-card').first();
    await expect(card).toBeVisible();

    if (direction === 'right') {
      await page.keyboard.press('ArrowRight');
    } else {
      await page.keyboard.press('ArrowLeft');
    }

    await page.waitForTimeout(500);

    const toast = page.locator('.toast.show');
    if (await toast.isVisible({ timeout: 2000 })) {
      const text = await toast.textContent();
      if (text?.includes('match')) {
        return true;
      }
    }
  }
  return false;
}

test.describe('Frequency PWA E2E Tests', () => {
  test.beforeEach(async ({ page }) => {
    captureConsole(page);
    await page.goto(BASE_URL);
    await waitForScreenReady(page, 'welcomeScreen');
  });

  test('User A: quick start, onboarding, swipe', async ({ page }) => {
    const displayName = `Alex${Date.now()}`;

    await quickStartUser(page, displayName, 25, 'San Francisco', 'woman');

    await completeOnboarding(page, {
      firstName: displayName,
      bio: 'Love hiking, good coffee, and indie games.',
      tastes: [
        { category: 'music', name: 'Radiohead', weight: 5 },
        { category: 'movies', name: 'Everything Everywhere All At Once', weight: 5 },
        { category: 'games', name: 'Hades', weight: 4 },
        { category: 'books', name: 'Dune', weight: 4 },
        { category: 'food', name: 'Thai', weight: 3 },
      ],
      easySituations: ['Deep 1-on-1 conversations', 'Solo travel', 'Learning new things'],
      hardSituations: [
        { situation: 'Large parties', trait: 4, helps: 'Having a quiet corner to recharge' },
        { situation: 'Conflict with partner', trait: 5, helps: 'Taking 20 min space then checking in gently' },
      ],
    });

    await expect(page.locator('#swipeScreen')).toBeVisible();
    await expect(page.locator('.swipe-card')).toBeVisible({ timeout: 10000 });

    await page.screenshot({ path: 'e2e-screenshots/usera-swipe.png', fullPage: true });
  });

  test('User B: quick start, onboarding, swipe right on everyone', async ({ page }) => {
    const displayName = `Jordan${Date.now()}`;

    await quickStartUser(page, displayName, 27, 'San Francisco', 'man');

    await completeOnboarding(page, {
      firstName: displayName,
      bio: 'Software engineer who loves sci-fi and board games.',
      tastes: [
        { category: 'music', name: 'Radiohead', weight: 5 },
        { category: 'movies', name: 'Inception', weight: 4 },
        { category: 'games', name: 'Hades', weight: 5 },
        { category: 'books', name: 'Project Hail Mary', weight: 5 },
        { category: 'food', name: 'Japanese', weight: 4 },
      ],
      easySituations: ['Board game nights', 'Deep conversations', 'Cooking together'],
      hardSituations: [
        { situation: 'Being rushed', trait: 3, helps: 'Clear communication about timeline' },
        { situation: 'Loud environments', trait: 4, helps: 'Noise-canceling headphones' },
      ],
    });

    await expect(page.locator('#swipeScreen')).toBeVisible();
    await expect(page.locator('.swipe-card')).toBeVisible({ timeout: 10000 });

    for (let i = 0; i < 10; i++) {
      await page.waitForSelector('.swipe-card', { timeout: 10000 });
      await page.keyboard.press('ArrowRight');
      await page.waitForTimeout(400);
    }

    await page.screenshot({ path: 'e2e-screenshots/userb-swipe.png', fullPage: true });
  });

  test('User A: check matches after mutual swipe', async ({ page }) => {
    const displayName = `Alex${Date.now()}`;

    await quickStartUser(page, displayName, 25, 'San Francisco', 'woman');

    await completeOnboarding(page, {
      firstName: displayName,
      bio: 'Love hiking, good coffee, and indie games.',
      tastes: [
        { category: 'music', name: 'Radiohead', weight: 5 },
        { category: 'movies', name: 'Everything Everywhere All At Once', weight: 5 },
        { category: 'games', name: 'Hades', weight: 4 },
        { category: 'books', name: 'Dune', weight: 4 },
        { category: 'food', name: 'Thai', weight: 3 },
      ],
      easySituations: ['Deep 1-on-1 conversations', 'Solo travel', 'Learning new things'],
      hardSituations: [
        { situation: 'Large parties', trait: 4, helps: 'Having a quiet corner to recharge' },
      ],
    });

    for (let i = 0; i < 10; i++) {
      await page.waitForSelector('.swipe-card', { timeout: 10000 });
      await page.keyboard.press('ArrowRight');
      await page.waitForTimeout(400);
    }

    await page.click('[data-screen="matches"]');
    await waitForScreenReady(page, 'matchesScreen');

    await page.waitForTimeout(2000);
    const matchItems = page.locator('.match-item');
    const count = await matchItems.count();

    if (count > 0) {
      await expect(matchItems.first()).toBeVisible();
      await page.screenshot({ path: 'e2e-screenshots/usera-matches.png', fullPage: true });

      await matchItems.first().click();
      await waitForScreenReady(page, 'matchDetailScreen');
      await page.waitForTimeout(1000);
      await page.screenshot({ path: 'e2e-screenshots/usera-match-detail.png', fullPage: true });
    } else {
      await page.screenshot({ path: 'e2e-screenshots/usera-no-matches.png', fullPage: true });
    }
  });

  test('Profile page shows private emotional data notice', async ({ page }) => {
    const displayName = `Taylor${Date.now()}`;

    await quickStartUser(page, displayName, 26, 'Austin', 'nonbinary');

    await completeOnboarding(page, {
      firstName: displayName,
      bio: 'Designer and photographer.',
      tastes: [
        { category: 'music', name: 'Tame Impala', weight: 4 },
        { category: 'books', name: 'The Creative Act', weight: 5 },
      ],
      easySituations: ['Photography walks', 'Quiet mornings'],
      hardSituations: [
        { situation: 'Tight deadlines', trait: 4, helps: 'Breaking tasks into small steps' },
      ],
    });

    await page.click('[data-screen="profile"]');
    await waitForScreenReady(page, 'profileScreen');

    await expect(page.locator('text=private')).toBeVisible({ timeout: 10000 });
    await expect(page.locator('text=never shared')).toBeVisible({ timeout: 10000 });
    await page.screenshot({ path: 'e2e-screenshots/profile-privacy.png', fullPage: true });
  });

  test('Settings page accessible and has logout', async ({ page }) => {
    const displayName = `Casey${Date.now()}`;

    await quickStartUser(page, displayName, 28, 'Seattle', 'woman');

    await completeOnboarding(page, {
      firstName: displayName,
      bio: 'Nurse who loves true crime podcasts.',
      tastes: [
        { category: 'tv_shows', name: 'The Bear', weight: 4 },
        { category: 'podcasts', name: 'Serial', weight: 5 },
      ],
      easySituations: ['Helping others', 'Late night talks'],
      hardSituations: [
        { situation: 'Emotional exhaustion', trait: 5, helps: 'Time alone in nature' },
      ],
    });

    await page.click('#btnSettings');
    await waitForScreenReady(page, 'settingsScreen');

    await expect(page.locator('text=Discovery Preferences')).toBeVisible();
    await expect(page.locator('text=Device Credentials')).toBeVisible();
    await expect(page.locator('text=Log Out')).toBeVisible();
    await page.screenshot({ path: 'e2e-screenshots/settings.png', fullPage: true });
  });

  test('Welcome screen renders', async ({ page }) => {
    await expect(page.locator('text=Find people who get you.')).toBeVisible();
    await expect(page.locator('button:has-text("Get Started")')).toBeVisible();
    await expect(page.locator('text=I already have a device secret')).toBeVisible();
    await page.screenshot({ path: 'e2e-screenshots/welcome.png', fullPage: true });
  });

  test('Quick start screen renders', async ({ page }) => {
    await page.click('button:has-text("Get Started")');
    await waitForScreenReady(page, 'quickStartScreen');
    await expect(page.locator('h1.auth-title:has-text("Create Account")')).toBeVisible();
    await expect(page.locator('#displayName')).toBeVisible();
    await expect(page.locator('#inviteCode')).toBeVisible();
    await expect(page.locator('#confirmedAdult')).toBeVisible();
    await page.screenshot({ path: 'e2e-screenshots/quickstart.png', fullPage: true });
  });

  test('Device secret login screen renders', async ({ page }) => {
    await page.click('text=I already have a device secret');
    await waitForScreenReady(page, 'deviceSecretScreen');
    await expect(page.locator('text=Sign In with Your Key')).toBeVisible();
    await expect(page.locator('input[name="device_secret"]')).toBeVisible();
    await page.screenshot({ path: 'e2e-screenshots/devicesecret.png', fullPage: true });
  });

  test('Onboarding renders all steps', async ({ page }) => {
    const displayName = `Test${Date.now()}`;
    await quickStartUser(page, displayName, 25, 'Test City', 'woman');
    await waitForScreenReady(page, 'onboardingScreen');
    await page.waitForSelector('#firstName', { state: 'visible', timeout: 15000 });
    await expect(page.locator('#firstName')).toBeVisible();

    // Fill first name to pass validation
    await page.fill('#firstName', displayName);
    await page.click('button:has-text("Next")');
    await page.waitForTimeout(300);
    await expect(page.locator('h2:has-text("Photos")')).toBeVisible();
    await page.click('button:has-text("Next")');
    await page.waitForTimeout(300);
    await expect(page.locator('h2:has-text("Your Tastes")')).toBeVisible();
    await page.click('button:has-text("Next")');
    await page.waitForTimeout(300);
    await expect(page.locator('h2:has-text("What Helps You")')).toBeVisible();
    await page.screenshot({ path: 'e2e-screenshots/onboarding-emotional.png', fullPage: true });
  });
});
test('Welcome screen is styled (not default browser styles)', async ({ page }) => {
  await page.goto(BASE_URL);
  await waitForScreenReady(page, 'welcomeScreen');
  await expect(page.locator('text=Find people who get you.')).toBeVisible();

  // Check that body has custom font-family (system stack - not browser default Times/serif)
  const bodyFontFamily = await page.evaluate(() => {
    return getComputedStyle(document.body).fontFamily;
  });
  // Should use our design system fonts (SF Pro, Inter, system-ui), not browser default Times/serif
  expect(bodyFontFamily.toLowerCase()).toMatch(/-apple-system|sf pro|inter|system-ui/);

  // Check that logo is not wider than viewport (responsive)
  const logo = page.locator('svg[viewBox="0 0 64 64"]').first();
  await expect(logo).toBeVisible();
  const logoBox = await logo.boundingBox();
  const viewport = page.viewportSize();
  expect(logoBox.width).toBeLessThanOrEqual(viewport.width * 0.9); // logo should fit within 90% of viewport

  // Check that button has custom styling (not default browser button)
  const btn = page.locator('button:has-text("Get Started")');
  await expect(btn).toBeVisible();
  const btnBg = await btn.evaluate(el => getComputedStyle(el).backgroundColor);
  // Should not be default browser button gray (rgb(238, 238, 238) or similar)
  expect(btnBg).not.toBe('rgb(238, 238, 238)');

  await page.screenshot({ path: 'e2e-screenshots/welcome-styled.png', fullPage: true });
  });

// Helper function to create user and complete onboarding
async function createUserAndOnboard(page, displayName, age, city, gender, userData) {
  await page.goto(BASE_URL);
  await waitForScreenReady(page, 'welcomeScreen');

  await page.click('button:has-text("Get Started")');
  await waitForScreenReady(page, 'quickStartScreen');

  await page.type('#displayName', displayName);
  await page.selectOption('#gender', gender);
  await page.type('#age', age.toString());
  if (city) {
    await page.type('#city', city);
  }
  await page.type('#inviteCode', 'dev-invite-123');
  await page.check('#confirmedAdult');

  await page.click('button:has-text("Create Account")');
  await page.waitForLoadState('networkidle');
  await waitForScreenReady(page, 'quickStartResultScreen');

  await page.click('button:has-text("Continue to Onboarding")');
  await waitForScreenReady(page, 'onboardingScreen');

  // Step 1: About
  await page.waitForSelector('#firstName', { state: 'visible', timeout: 15000 });
  await page.type('#firstName', userData.firstName);
  await page.type('#bio', userData.bio);
  await page.click('button:has-text("Next")');
  await page.waitForTimeout(500);

  // Step 2: Photos - skip
  await page.waitForSelector('h2.onboarding-title:has-text("Photos")', { state: 'visible', timeout: 10000 });
  await expect(page.locator('h2:has-text("Photos")')).toBeVisible();
  await page.click('button:has-text("Next")');
  await page.waitForTimeout(500);

  // Step 3: Tastes
  await page.waitForSelector('h2.onboarding-title:has-text("Your Tastes")', { state: 'visible', timeout: 10000 });
  await expect(page.locator('h2:has-text("Your Tastes")')).toBeVisible();
  for (const taste of userData.tastes) {
    const input = page.locator(`.taste-input-field[data-category="${taste.category}"]`);
    await input.type(taste.name);
    await page.selectOption(`.weight-select[data-category="${taste.category}"]`, taste.weight.toString());
    await input.press('Enter');
  }
  await page.click('button:has-text("Next")');
  await page.waitForTimeout(500);

  // Step 4: Emotional
  await page.waitForSelector('h2.onboarding-title:has-text("What Helps You")', { state: 'visible', timeout: 10000 });
  await expect(page.locator('h2:has-text("What Helps You")')).toBeVisible();
  if (userData.easySituations?.length) {
    for (const situation of userData.easySituations) {
      await page.type('#easyInput', situation);
      await page.keyboard.press('Enter');
    }
  }
  if (userData.hardSituations?.length) {
    for (const hs of userData.hardSituations) {
      await page.click('#addHardBtn');
      await page.waitForTimeout(100);
      const hardInputs = page.locator('.hard-situation');
      const count = await hardInputs.count();
      const last = hardInputs.nth(count - 1);
      await last.locator('.hard-situation-input').fill(hs.situation);
      await last.locator('.hard-trait-input').fill(hs.trait.toString());
      await last.locator('.hard-helps-input').fill(hs.helps);
    }
  }
  await page.click('button:has-text("Finish")');
  await waitForScreenReady(page, 'swipeScreen');

  // Get device secret for later sign-in
  const deviceSecret = await getDeviceSecret(page);
  return deviceSecret;
}
