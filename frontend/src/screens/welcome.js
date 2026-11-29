import { api } from '../api.js';
import { store } from '../store.js';
import { router } from '../router.js';
import { showToast } from '../toast.js';

export async function renderWelcome() {
  return `
    <div class="screen active auth-screen" id="welcomeScreen">
      <svg class="auth-logo" viewBox="0 0 128 128" fill="none" xmlns="http://www.w3.org/2000/svg">
        <rect width="128" height="128" rx="28" fill="#1a1a2e"/>
        <path d="M32 64 Q32 40 56 40 Q80 40 80 64 Q80 88 56 88 Q32 88 32 64 Z" fill="none" stroke="#e8e8e8" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M72 64 Q72 48 88 48 Q104 48 104 64 Q104 80 88 80 Q72 80 72 64 Z" fill="none" stroke="#e8e8e8" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M56 40 Q56 24 72 24 Q88 24 88 40" fill="none" stroke="#e8e8e8" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M72 88 Q72 104 88 104 Q104 104 104 88" fill="none" stroke="#e8e8e8" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
        <circle cx="44" cy="52" r="3" fill="#e8e8e8"/>
        <circle cx="44" cy="76" r="3" fill="#e8e8e8"/>
        <circle cx="96" cy="52" r="3" fill="#e8e8e8"/>
        <circle cx="96" cy="76" r="3" fill="#e8e8e8"/>
      </svg>
      <h1 class="auth-title">Welcome to Frequency</h1>
      <p class="auth-subtitle">Find people who get you. Match on taste, connect on depth.</p>
      <div class="auth-form">
        <button type="button" class="btn btn-primary btn-block" id="btnQuickStart">Quick Start</button>
        <div class="auth-divider">or</div>
        <button type="button" class="btn btn-secondary btn-block" id="btnDeviceSecret">Sign in with Device Secret</button>
      </div>
      <p class="auth-footer">By continuing, you agree to our <a href="#">Terms</a> and <a href="#">Privacy Policy</a>.</p>
    </div>
  `;
}

export async function renderQuickStart() {
  return `
    <div class="screen active auth-screen" id="quickStartScreen">
      <svg class="auth-logo" viewBox="0 0 128 128" fill="none" xmlns="http://www.w3.org/2000/svg">
        <rect width="128" height="128" rx="28" fill="#1a1a2e"/>
        <path d="M32 64 Q32 40 56 40 Q80 40 80 64 Q80 88 56 88 Q32 88 32 64 Z" fill="none" stroke="#e8e8e8" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M72 64 Q72 48 88 48 Q104 48 104 64 Q104 80 88 80 Q72 80 72 64 Z" fill="none" stroke="#e8e8e8" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M56 40 Q56 24 72 24 Q88 24 88 40" fill="none" stroke="#e8e8e8" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M72 88 Q72 104 88 104 Q104 104 104 88" fill="none" stroke="#e8e8e8" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
        <circle cx="44" cy="52" r="3" fill="#e8e8e8"/>
        <circle cx="44" cy="76" r="3" fill="#e8e8e8"/>
        <circle cx="96" cy="52" r="3" fill="#e8e8e8"/>
        <circle cx="96" cy="76" r="3" fill="#e8e8e8"/>
      </svg>
      <h1 class="auth-title">Quick Start</h1>
      <p class="auth-subtitle">Create your profile in seconds. You need an invite code.</p>
      <div class="auth-form">
        <form id="quickStartForm" novalidate>
          <div class="input-group">
            <label class="input-label" for="displayName">Display Name</label>
            <input type="text" id="displayName" name="display_name" placeholder="Alex" required maxlength="50" autocomplete="username">
            <p class="input-hint">This is how others will see you</p>
          </div>
          <div class="input-group">
            <label class="input-label" for="gender">Gender</label>
            <select id="gender" name="gender" required>
              <option value="">Select...</option>
              <option value="woman">Woman</option>
              <option value="man">Man</option>
              <option value="nonbinary">Non-binary</option>
              <option value="other">Other</option>
              <option value="prefer_not">Prefer not to say</option>
            </select>
          </div>
          <div class="input-group">
            <label class="input-label" for="age">Age</label>
            <input type="number" id="age" name="age" placeholder="25" required min="18" max="120" autocomplete="off">
            <p class="input-hint">Must be 18 or older</p>
          </div>
          <div class="input-group">
            <label class="input-label" for="city">City (optional)</label>
            <input type="text" id="city" name="city" placeholder="San Francisco" maxlength="100" autocomplete="address-level2">
          </div>
          <div class="input-group">
            <label class="input-label" for="inviteCode">Invite Code</label>
            <input type="text" id="inviteCode" name="invite_code" placeholder="dev-invite-123" required maxlength="50" autocomplete="off">
          </div>
          <div class="input-group checkbox-group">
            <input type="checkbox" id="confirmedAdult" name="confirmed_adult" required>
            <label for="confirmedAdult">I confirm I am 18 years or older</label>
          </div>
          <button type="submit" class="btn btn-primary btn-block">Create Account</button>
        </form>
      </div>
      <p class="auth-footer"><a href="#" id="linkBackWelcome">Back to welcome</a></p>
    </div>
  `;
}

export async function renderDeviceSecretLogin() {
  return `
    <div class="screen active auth-screen" id="deviceSecretScreen">
      <svg class="auth-logo" viewBox="0 0 128 128" fill="none" xmlns="http://www.w3.org/2000/svg">
        <rect width="128" height="128" rx="28" fill="#1a1a2e"/>
        <path d="M32 64 Q32 40 56 40 Q80 40 80 64 Q80 88 56 88 Q32 88 32 64 Z" fill="none" stroke="#e8e8e8" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M72 64 Q72 48 88 48 Q104 48 104 64 Q104 80 88 80 Q72 80 72 64 Z" fill="none" stroke="#e8e8e8" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M56 40 Q56 24 72 24 Q88 24 88 40" fill="none" stroke="#e8e8e8" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M72 88 Q72 104 88 104 Q104 104 104 88" fill="none" stroke="#e8e8e8" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
        <circle cx="44" cy="52" r="3" fill="#e8e8e8"/>
        <circle cx="44" cy="76" r="3" fill="#e8e8e8"/>
        <circle cx="96" cy="52" r="3" fill="#e8e8e8"/>
        <circle cx="96" cy="76" r="3" fill="#e8e8e8"/>
      </svg>
      <h1 class="auth-title">Sign In with Device Secret</h1>
      <p class="auth-subtitle">Enter your device secret to access your account.</p>
      <div class="auth-form">
        <form id="deviceSecretForm" novalidate>
          <div class="input-group">
            <label class="input-label" for="deviceSecret">Device Secret</label>
            <input type="password" id="deviceSecret" name="device_secret" placeholder="Paste your device secret here" required autocomplete="off">
            <p class="input-hint">Your 32-byte device secret (looks like: abc123...xyz)</p>
          </div>
          <button type="submit" class="btn btn-primary btn-block">Sign In</button>
        </form>
      </div>
      <p class="auth-footer"><a href="#" id="linkBackWelcome">Back to welcome</a></p>
    </div>
  `;
}

export async function renderQuickStartResult() {
  const deviceSecret = localStorage.getItem('device_secret') || '';
  const recoveryCode = localStorage.getItem('recovery_code') || '';
  const displayName = store.user?.first_name || '';

  return `
    <div class="screen active auth-screen" id="quickStartResultScreen">
      <svg class="auth-logo" viewBox="0 0 128 128" fill="none" xmlns="http://www.w3.org/2000/svg">
        <rect width="128" height="128" rx="28" fill="#1a1a2e"/>
        <path d="M32 64 Q32 40 56 40 Q80 40 80 64 Q80 88 56 88 Q32 88 32 64 Z" fill="none" stroke="#e8e8e8" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M72 64 Q72 48 88 48 Q104 48 104 64 Q104 80 88 80 Q72 80 72 64 Z" fill="none" stroke="#e8e8e8" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M56 40 Q56 24 72 24 Q88 24 88 40" fill="none" stroke="#e8e8e8" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M72 88 Q72 104 88 104 Q104 104 104 88" fill="none" stroke="#e8e8e8" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
        <circle cx="44" cy="52" r="3" fill="#e8e8e8"/>
        <circle cx="44" cy="76" r="3" fill="#e8e8e8"/>
        <circle cx="96" cy="52" r="3" fill="#e8e8e8"/>
        <circle cx="96" cy="76" r="3" fill="#e8e8e8"/>
      </svg>
      <h1 class="auth-title">Account Created!</h1>
      <p class="auth-subtitle">Welcome, ${displayName}! Save these credentials securely.</p>
      <div class="auth-form">
        <div class="credential-box">
          <h3>Device Secret (save this!)</h3>
          <code id="deviceSecretDisplay">${deviceSecret}</code>
          <button type="button" class="btn btn-secondary btn-sm" id="copyDeviceSecret">Copy</button>
        </div>
        <div class="credential-box">
          <h3>Recovery Code (save this too!)</h3>
          <code id="recoveryCodeDisplay">${recoveryCode || 'Not generated'}</code>
          <button type="button" class="btn btn-secondary btn-sm" id="copyRecoveryCode">Copy</button>
        </div>
        <p class="input-hint"><strong>Important:</strong> These are shown only once. Save them in a password manager or secure location. You'll need the device secret to sign in on this or any device.</p>
        <button type="button" class="btn btn-primary btn-block" id="btnContinueOnboarding">Continue to Onboarding</button>
      </div>
    </div>
  `;
}

export function bindWelcomeEvents() {
  const btnQuickStart = document.getElementById('btnQuickStart');
  const btnDeviceSecret = document.getElementById('btnDeviceSecret');

  if (btnQuickStart) {
    btnQuickStart.addEventListener('click', () => router.navigate('quickStart'));
  }
  if (btnDeviceSecret) {
    btnDeviceSecret.addEventListener('click', () => router.navigate('deviceSecret'));
  }
}

export function bindQuickStartEvents() {
  const form = document.getElementById('quickStartForm');
  const linkBack = document.getElementById('linkBackWelcome');

  if (form) {
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const formData = new FormData(form);
      const data = Object.fromEntries(formData);
      data.confirmed_adult = formData.get('confirmed_adult') === 'on';
      data.age = parseInt(data.age, 10);

      const submitBtn = form.querySelector('button[type="submit"]');
      submitBtn.disabled = true;
      submitBtn.textContent = 'Creating account...';

      try {
        const result = await api.auth.quickStart(data);
        localStorage.setItem('access_token', result.access_token);
        localStorage.setItem('refresh_token', result.refresh_token || '');
        // Store device secret and recovery code for display on result screen
        localStorage.setItem('device_secret', result.device_secret);
        if (result.recovery_code) {
          localStorage.setItem('recovery_code', result.recovery_code);
        }
        store.setUser({
          id: result.user_id,
          first_name: result.display_name,
        });
        // Navigate to result screen (will render via router)
        router.navigate('quickStartResult');
      } catch (err) {
        showToast(err.message, 'error');
      } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = 'Create Account';
      }
    });
  }

  if (linkBack) {
    linkBack.addEventListener('click', (e) => {
      e.preventDefault();
      router.navigate('welcome');
    });
  }
}

export function bindDeviceSecretEvents() {
  const form = document.getElementById('deviceSecretForm');
  const linkBack = document.getElementById('linkBackWelcome');

  if (form) {
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const formData = new FormData(form);
      const data = Object.fromEntries(formData);

      const submitBtn = form.querySelector('button[type="submit"]');
      submitBtn.disabled = true;
      submitBtn.textContent = 'Signing in...';

      try {
        const result = await api.auth.deviceSecret(data);
        localStorage.setItem('access_token', result.access_token);
        localStorage.setItem('refresh_token', result.refresh_token || '');
        store.setUser({
          id: result.user_id,
          first_name: result.display_name,
        });
        showToast('Welcome back!');
        router.navigate('onboarding');
      } catch (err) {
        showToast(err.message, 'error');
      } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = 'Sign In';
      }
    });
  }

  if (linkBack) {
    linkBack.addEventListener('click', (e) => {
      e.preventDefault();
      router.navigate('welcome');
    });
  }
}

export function bindQuickStartResultEvents() {
  const btnContinue = document.getElementById('btnContinueOnboarding');
  const copyDeviceSecret = document.getElementById('copyDeviceSecret');
  const copyRecoveryCode = document.getElementById('copyRecoveryCode');

  if (btnContinue) {
    btnContinue.addEventListener('click', () => router.navigate('onboarding'));
  }
  if (copyDeviceSecret) {
    copyDeviceSecret.addEventListener('click', () => {
      const text = document.getElementById('deviceSecretDisplay').textContent;
      navigator.clipboard.writeText(text);
      showToast('Device secret copied!');
    });
  }
  if (copyRecoveryCode) {
    copyRecoveryCode.addEventListener('click', () => {
      const text = document.getElementById('recoveryCodeDisplay').textContent;
      navigator.clipboard.writeText(text);
      showToast('Recovery code copied!');
    });
  }
}