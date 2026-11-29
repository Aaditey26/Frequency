import { renderWelcome, renderSignup, bindWelcomeEvents, bindSignupEvents } from './welcome.js';
import { renderOnboarding, bindOnboardingEvents } from './onboarding.js';
import { renderSwipe, bindSwipeEvents } from './swipe.js';
import { renderMatches, bindMatchesEvents } from './matches.js';
import { renderMatchDetail, bindMatchDetailEvents } from './matchDetail.js';
import { renderProfile, bindProfileEvents } from './profile.js';
import { renderSettings, bindSettingsEvents } from './settings.js';

const screenRenderers = {
  welcome: renderWelcome,
  signup: renderSignup,
  onboarding: renderOnboarding,
  swipe: renderSwipe,
  matches: renderMatches,
  matchDetail: renderMatchDetail,
  profile: renderProfile,
  settings: renderSettings,
};

const screenBindings = {
  welcome: bindWelcomeEvents,
  signup: bindSignupEvents,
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

  // Bind events for new screen (deferred to next tick)
  setTimeout(() => {
    const binder = screenBindings[screenName];
    if (binder) {
      currentBindings = binder() || {};
    }
  }, 0);

  return html;
}