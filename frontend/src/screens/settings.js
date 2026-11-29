import { api } from '../api.js';
import { store } from '../store.js';
import { router } from '../router.js';
import { showToast } from '../toast.js';

export async function renderSettings() {
  const user = store.user;
  if (!user) {
    router.navigate('welcome');
    return '';
  }

  return `
    <div class="screen active" id="settingsScreen">
      <div class="page">
        <div class="page-header">
          <h1 class="page-title">Settings</h1>
        </div>

        <div class="card" style="margin-bottom:24px;">
          <div class="card-header">
            <h3 style="font-size:var(--text-lg); font-weight:600;">Account</h3>
          </div>
          <div class="card-body">
            <div class="settings-item">
              <div class="settings-item-info">
                <span class="settings-item-title">Email</span>
                <span class="settings-item-desc" id="settingsEmail">${user.email}</span>
              </div>
            </div>
            <div class="settings-item">
              <div class="settings-item-info">
                <span class="settings-item-title">Name</span>
                <span class="settings-item-desc" id="settingsName">${user.first_name}</span>
              </div>
            </div>
            <div class="settings-item">
              <div class="settings-item-info">
                <span class="settings-item-title">City</span>
                <span class="settings-item-desc" id="settingsCity">${user.city || 'Not set'}</span>
              </div>
            </div>
            <div class="settings-item">
              <div class="settings-item-info">
                <span class="settings-item-title">Gender</span>
                <span class="settings-item-desc" id="settingsGender">${user.gender || 'Not set'}</span>
              </div>
            </div>
          </div>
        </div>

        <div class="card" style="margin-bottom:24px;">
          <div class="card-header">
            <h3 style="font-size:var(--text-lg); font-weight:600;">Matching Preferences</h3>
          </div>
          <div class="card-body">
            <form id="preferencesForm">
              <div class="input-group">
                <label class="input-label">Age Range</label>
                <div style="display:flex; gap:12px;">
                  <div class="input-group" style="margin-bottom:0; flex:1;">
                    <label class="input-label" style="font-size:11px; margin-bottom:4px;">Min</label>
                    <input type="number" id="prefMinAge" min="18" max="99" value="18" style="width:100%;">
                  </div>
                  <div class="input-group" style="margin-bottom:0; flex:1;">
                    <label class="input-label" style="font-size:11px; margin-bottom:4px;">Max</label>
                    <input type="number" id="prefMaxAge" min="18" max="99" value="99" style="width:100%;">
                  </div>
                </div>
              </div>
              <div class="input-group">
                <label class="input-label">Genders of Interest</label>
                <div style="display:flex; flex-wrap:wrap; gap:8px;">
                  <label style="display:flex; align-items:center; gap:6px; cursor:pointer;"><input type="checkbox" name="genders" value="woman" checked> Women</label>
                  <label style="display:flex; align-items:center; gap:6px; cursor:pointer;"><input type="checkbox" name="genders" value="man" checked> Men</label>
                  <label style="display:flex; align-items:center; gap:6px; cursor:pointer;"><input type="checkbox" name="genders" value="nonbinary" checked> Non-binary</label>
                  <label style="display:flex; align-items:center; gap:6px; cursor:pointer;"><input type="checkbox" name="genders" value="everyone"> Everyone</label>
                </div>
              </div>
              <div class="input-group">
                <label class="input-label">Cities (optional, comma-separated)</label>
                <input type="text" id="prefCities" placeholder="New York, San Francisco, Austin" style="width:100%;">
                <p class="input-hint">Leave empty for all cities</p>
              </div>
              <div class="input-group">
                <label class="input-label">Max Distance (km, optional)</label>
                <input type="number" id="prefMaxDistance" min="1" max="1000" placeholder="50" style="width:100%;">
              </div>
              <button type="submit" class="btn btn-primary btn-block" style="margin-top:8px;">Save Preferences</button>
            </form>
          </div>
        </div>

        <div class="card" style="margin-bottom:24px;">
          <div class="card-header">
            <h3 style="font-size:var(--text-lg); font-weight:600;">Notifications</h3>
          </div>
          <div class="card-body">
            <div class="settings-item">
              <div class="settings-item-info">
                <span class="settings-item-title">New Matches</span>
                <span class="settings-item-desc">Get notified when you match with someone</span>
              </div>
              <div class="toggle active" id="toggleMatches" role="switch" aria-checked="true" tabindex="0"></div>
            </div>
            <div class="settings-item">
              <div class="settings-item-info">
                <span class="settings-item-title">Messages</span>
                <span class="settings-item-desc">Get notified when you receive a message</span>
              </div>
              <div class="toggle active" id="toggleMessages" role="switch" aria-checked="true" tabindex="0"></div>
            </div>
            <div class="settings-item">
              <div class="settings-item-info">
                <span class="settings-item-title">Super Likes</span>
                <span class="settings-item-desc">Get notified when someone Super Likes you</span>
              </div>
              <div class="toggle" id="toggleSuperLikes" role="switch" aria-checked="false" tabindex="0"></div>
            </div>
          </div>
        </div>

        <div class="card" style="margin-bottom:24px;">
          <div class="card-header">
            <h3 style="font-size:var(--text-lg); font-weight:600;">Privacy & Safety</h3>
          </div>
          <div class="card-body">
            <div class="settings-item">
              <div class="settings-item-info">
                <span class="settings-item-title">Show me on Frequency</span>
                <span class="settings-item-desc">Your profile appears in others\' feeds</span>
              </div>
              <div class="toggle active" id="toggleDiscoverable" role="switch" aria-checked="true" tabindex="0"></div>
            </div>
            <div class="settings-item">
              <div class="settings-item-info">
                <span class="settings-item-title">Show distance</span>
                <span class="settings-item-desc">Show approximate distance to other users</span>
              </div>
              <div class="toggle" id="toggleDistance" role="switch" aria-checked="false" tabindex="0"></div>
            </div>
            <button class="btn btn-secondary btn-block" id="btnBlockedUsers" style="margin-top:8px; text-align:left; justify-content:flex-start;">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="12" cy="12" r="10"/><line x1="4.93" y1="4.93" x2="19.07" y2="19.07"/></svg>
              Blocked Users
            </button>
          </div>
        </div>

        <div class="card" style="margin-bottom:24px;">
          <div class="card-header">
            <h3 style="font-size:var(--text-lg); font-weight:600;">Data & Privacy</h3>
          </div>
          <div class="card-body">
            <button class="btn btn-secondary btn-block" id="btnExportData" style="text-align:left; justify-content:flex-start; margin-bottom:8px;">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><polyline points="7 10 12 15 17 10"></polyline><line x1="12" y1="15" x2="12" y2="3"></line></svg>
              Export My Data
            </button>
            <button class="btn btn-secondary btn-block" id="btnPrivacyPolicy" style="text-align:left; justify-content:flex-start;">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path></svg>
              Privacy Policy
            </button>
          </div>
        </div>

        <div class="card">
          <div class="card-body">
            <button class="btn btn-danger btn-block" id="btnLogout">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"></path><polyline points="16 17 21 12 16 7"></polyline><line x1="21" y1="12" x2="9" y2="12"></line></svg>
              Log Out
            </button>
          </div>
        </div>
      </div>
    </div>
  `;
}

export async function bindSettingsEvents() {
  const user = store.user;
  if (!user) return;

  // Load preferences
  try {
    const prefs = await api.preferences.get();
    if (prefs) {
      document.getElementById('prefMinAge').value = prefs.min_age;
      document.getElementById('prefMaxAge').value = prefs.max_age;
      document.getElementById('prefCities').value = (prefs.cities_of_interest || []).join(', ');
      document.getElementById('prefMaxDistance').value = prefs.max_distance_km || '';
      document.querySelectorAll('input[name="genders"]').forEach(cb => {
        cb.checked = prefs.genders_of_interest?.includes(cb.value) || false;
      });
    }
  } catch {}

  // Preferences form
  document.getElementById('preferencesForm')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = e.target.querySelector('button[type="submit"]');
    btn.disabled = true;
    btn.textContent = 'Saving...';

    try {
      const genders = Array.from(document.querySelectorAll('input[name="genders"]:checked')).map(cb => cb.value);
      const cities = document.getElementById('prefCities').value.split(',').map(s => s.trim()).filter(Boolean);
      await api.preferences.update({
        min_age: parseInt(document.getElementById('prefMinAge').value),
        max_age: parseInt(document.getElementById('prefMaxAge').value),
        genders_of_interest: genders,
        cities_of_interest: cities,
        max_distance_km: document.getElementById('prefMaxDistance').value ? parseInt(document.getElementById('prefMaxDistance').value) : null,
      });
      showToast('Preferences saved');
    } catch (err) {
      showToast(err.message, 'error');
    } finally {
      btn.disabled = false;
      btn.textContent = 'Save Preferences';
    }
  });

  // Toggles
  document.querySelectorAll('.toggle').forEach(toggle => {
    toggle.addEventListener('click', () => {
      toggle.classList.toggle('active');
      toggle.setAttribute('aria-checked', toggle.classList.contains('active'));
    });
    toggle.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        toggle.click();
      }
    });
  });

  // Blocked users
  document.getElementById('btnBlockedUsers')?.addEventListener('click', async () => {
    try {
      const response = await api.block.list();
      const blocks = response.blocks || [];
      if (blocks.length === 0) {
        showToast('No blocked users');
        return;
      }
      const list = blocks.map(b => `${b.blocked_user?.first_name || 'Unknown'} (${b.reason || 'No reason'})`).join('\n');
      alert('Blocked users:\n' + list);
    } catch (err) {
      showToast(err.message, 'error');
    }
  });

  // Export data
  document.getElementById('btnExportData')?.addEventListener('click', async () => {
    try {
      const [profile, emotional, preferences, matches, blocks] = await Promise.all([
        api.profile.get().catch(() => null),
        api.emotional.get().catch(() => null),
        api.preferences.get().catch(() => null),
        api.matches.list().catch(() => ({ matches: [] })),
        api.block.list().catch(() => ({ blocks: [] })),
      ]);
      const data = { profile, emotional, preferences, matches: matches.matches, blocks: blocks.blocks };
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `frequency-data-${Date.now()}.json`;
      a.click();
      URL.revokeObjectURL(url);
      showToast('Data exported');
    } catch (err) {
      showToast(err.message, 'error');
    }
  });

  // Privacy policy
  document.getElementById('btnPrivacyPolicy')?.addEventListener('click', () => {
    window.open('/privacy.html', '_blank');
  });

  // Logout
  document.getElementById('btnLogout')?.addEventListener('click', async () => {
    if (confirm('Log out?')) {
      try {
        await api.auth.logout();
      } catch {}
      store.clearUser();
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      router.navigate('welcome');
    }
  });
}

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}