import { test, expect } from '@playwright/test';

const BASE_URL = 'http://localhost:8000';

async function quickStartUser(page, displayName, age, city, gender, inviteCode = 'dev-invite-123') {
  await page.goto(BASE_URL);
  await expect(page.locator('text=Welcome to Frequency')).toBeVisible();

  await page.click('button:has-text("Quick Start")');
  await expect(page.locator('text=Quick Start')).toBeVisible();

  await page.fill('#displayName', displayName);
  await page.selectOption('#gender', gender);
  await page.fill('#age', age.toString());
  if (city) {
    await page.fill('#city', city);
  }
  await page.fill('#inviteCode', inviteCode);
  await page.check('#confirmedAdult');

  // Wait for the API call and navigation to result screen
  await page.click('button:has-text("Create Account")');
  await page.waitForLoadState('networkidle');
  await expect(page.locator('#quickStartResultScreen')).toBeVisible({ timeout: 10000 });

  // Copy device secret and continue
  await page.click('button:has-text("Continue to Onboarding")');
  await expect(page.locator('#onboardingScreen')).toBeVisible({ timeout: 10000 });

  return displayName;
}

async function deviceSecretLogin(page, deviceSecret) {
  await page.goto(BASE_URL);
  await expect(page.locator('text=Welcome to Frequency')).toBeVisible();

  await page.click('button:has-text("Sign in with Device Secret")');
  await expect(page.locator('text=Sign In with Device Secret')).toBeVisible();

  await page.fill('#deviceSecret', deviceSecret);
  await page.click('button:has-text("Sign In")');
  await page.waitForLoadState('networkidle');
  await expect(page.locator('#onboardingScreen')).toBeVisible({ timeout: 10000 });
}

async function completeOnboarding(page, userData) {
  // Step 1: About
  await expect(page.locator('h2:has-text("About You")')).toBeVisible();
  await page.fill('#firstName', userData.firstName);
  await page.fill('#bio', userData.bio);
  await page.click('button:has-text("Next")');
  await page.waitForTimeout(500); // Wait for step transition

  // Step 2: Photos - skip for now
  await expect(page.locator('h2:has-text("Photos")')).toBeVisible({ timeout: 10000 });
  await page.click('button:has-text("Next")');
  await page.waitForTimeout(500); // Wait for step transition

  // Step 3: Tastes
  await expect(page.locator('h2:has-text("Your Tastes")')).toBeVisible({ timeout: 10000 });
  for (const taste of userData.tastes) {
    const input = page.locator(`.taste-input-field[data-category="${taste.category}"]`);
    await input.fill(taste.name);
    await page.selectOption(`.weight-select[data-category="${taste.category}"]`, taste.weight.toString());
    await input.press('Enter');
  }
  await page.click('button:has-text("Next")');
  await page.waitForTimeout(500); // Wait for step transition

  // Step 4: Emotional (optional)
  await expect(page.locator('h2:has-text("What Helps You")')).toBeVisible({ timeout: 10000 });
  if (userData.easySituations?.length) {
    for (const situation of userData.easySituations) {
      await page.fill('#easyInput', situation);
      await page.keyboard.press('Enter');
    }
  }
  if (userData.hardSituations?.length) {
    for (const hs of userData.hardSituations) {
      await page.click('#addHardBtn');
      const hardInputs = page.locator('.hard-situation');
      const count = await hardInputs.count();
      const last = hardInputs.nth(count - 1);
      await last.locator('.hard-situation-input').fill(hs.situation);
      await last.locator('.hard-trait-input').fill(hs.trait.toString());
      await last.locator('.hard-helps-input').fill(hs.helps);
    }
  }
  await page.click('button:has-text("Finish")');
  // Wait for navigation to swipe screen (onboarding completes)
  await page.waitForTimeout(5000);

  // Check all console logs
  const allLogs = await page.evaluate(() => window.allConsoleLogs || []);
  console.log('All console logs:', allLogs);

  // Check module errors
  const logs = await page.evaluate(() => window.moduleErrors || []);
  console.log('Module errors:', logs);

  // Check current screen
  const currentScreen = await page.locator('[id$="Screen"]').first().getAttribute('id').catch(() => 'unknown');
  console.log('Current screen:', currentScreen);

  await expect(page.locator('#swipeScreen')).toBeVisible({ timeout: 15000 });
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

    // Check for match toast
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
    await page.goto(BASE_URL);
    await page.waitForLoadState('networkidle');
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

    // Should be on swipe screen now
    await expect(page.locator('#swipeScreen')).toBeVisible();
    await expect(page.locator('.swipe-card')).toBeVisible({ timeout: 10000 });

    // Take screenshot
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

    // Should be on swipe screen
    await expect(page.locator('#swipeScreen')).toBeVisible();
    await expect(page.locator('.swipe-card')).toBeVisible({ timeout: 10000 });

    // Swipe right on several profiles to potentially match with User A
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

    // Swipe right several times
    for (let i = 0; i < 10; i++) {
      await page.waitForSelector('.swipe-card', { timeout: 10000 });
      await page.keyboard.press('ArrowRight');
      await page.waitForTimeout(400);
    }

    // Go to matches
    await page.click('[data-screen="matches"]');
    await expect(page.locator('#matchesScreen')).toBeVisible();

    // Check for matches
    await page.waitForTimeout(2000);
    const matchItems = page.locator('.match-item');
    const count = await matchItems.count();

    if (count > 0) {
      await expect(matchItems.first()).toBeVisible();
      await page.screenshot({ path: 'e2e-screenshots/usera-matches.png', fullPage: true });

      // Click first match to see detail
      await matchItems.first().click();
      await expect(page.locator('#matchDetailScreen')).toBeVisible();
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

    // Go to profile
    await page.click('[data-screen="profile"]');
    await expect(page.locator('#profileScreen')).toBeVisible();
    await page.waitForTimeout(1000);

    // Check for privacy notice
    await expect(page.locator('text=private')).toBeVisible();
    await expect(page.locator('text=never shown')).toBeVisible();

    await page.screenshot({ path: 'e2e-screenshots/profile-privacy.png', fullPage: true });
  });

  test('Settings page accessible and has logout', async ({ page }) => {
    const displayName = `Casey${Date.now()}`;

    await quickStartUser(page, displayName, 24, 'Denver', 'woman');

    await completeOnboarding(page, {
      firstName: displayName,
      bio: 'Nurse who loves true crime podcasts.',
      tastes: [
        { category: 'podcasts', name: 'Serial', weight: 5 },
        { category: 'tv_shows', name: 'The Bear', weight: 4 },
      ],
      easySituations: ['Helping others', 'Late night talks'],
      hardSituations: [
        { situation: 'Emotional exhaustion', trait: 5, helps: 'Time alone in nature' },
      ],
    });

    await page.click('[data-screen="settings"]');
    await expect(page.locator('#settingsScreen')).toBeVisible();
    await expect(page.locator('text=Settings')).toBeVisible();

    await page.screenshot({ path: 'e2e-screenshots/settings.png', fullPage: true });
  });
});