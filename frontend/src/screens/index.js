import { renderWelcome, renderQuickStart, renderDeviceSecretLogin, renderQuickStartResult, bindWelcomeEvents, bindQuickStartEvents, bindDeviceSecretEvents, bindQuickStartResultEvents } from './welcome.js';
import { renderOnboarding, bindOnboardingEvents } from './onboarding.js';
import { renderSwipe, bindSwipeEvents } from './swipe.js';
import { renderMatches, bindMatchesEvents } from './matches.js';
import { renderMatchDetail, bindMatchDetailEvents } from './matchDetail.js';
import { renderProfile, bindProfileEvents } from './profile.js';
import { renderSettings, bindSettingsEvents } from './settings.js';

const screenRenderers = {
  welcome: renderWelcome,
  quickStart: renderQuickStart,
  deviceSecret: renderDeviceSecretLogin,
  quickStartResult: renderQuickStartResult,
  onboarding: renderOnboarding,
  swipe: renderSwipe,
  matches: renderMatches,
  matchDetail: renderMatchDetail,
  profile: renderProfile,
  settings: renderSettings,
};

const screenBindings = {
  welcome: bindWelcomeEvents,
  quickStart: bindQuickStartEvents,
  deviceSecret: bindDeviceSecretEvents,
  quickStartResult: bindQuickStartResultEvents,
  onboarding: bindOnboardingEvents,
  swipe: bindSwipeEvents,
  matches: bindMatchesEvents,
  matchDetail: bindMatchDetailEvents,
  profile: bindProfileEvents,
  settings: bindSettingsEvents,
};

let currentBindings = null;

export async function renderScreen(screenName, user) {
  // Check auth requirements
  const authRequired = ['onboarding', 'swipe', 'matches', 'matchDetail', 'profile', 'settings'];
  if (authRequired.includes(screenName) && !user) {
    return await screenRenderers.welcome();
  }

  const renderer = screenRenderers[screenName] || screenRenderers.welcome;
  const html = await renderer();

  // Clean up previous bindings
  if (currentBindings && typeof currentBindings.cleanup === 'function') {
    currentBindings.cleanup();
  }

  // Bind events for new screen (synchronously after HTML is inserted)
  // The caller (renderCurrentScreen) sets main.innerHTML = html, then calls this
  // We use a microtask to ensure DOM is ready
  queueMicrotask(() => {
    const binder = screenBindings[screenName];
    if (binder) {
      currentBindings = binder() || {};
    }
  });

  return html;
}