import { api } from '../api.js';
import { store } from '../store.js';
import { router } from '../router.js';
import { showToast } from '../toast.js';

export async function renderProfile() {
  const user = store.user;
  if (!user) {
    router.navigate('welcome');
    return '';
  }

  return `
    <div class="screen active" id="profileScreen">
      <div class="page">
        <div class="page-header">
          <h1 class="page-title">My Profile</h1>
        </div>

        <div class="card" style="margin-bottom:24px;">
          <div class="card-body" style="text-align:center; padding-top:32px; padding-bottom:24px;">
            <div class="avatar avatar-xl" style="margin:0 auto 16px;">${escapeHtml(user.first_name.charAt(0).toUpperCase())}</div>
            <h2 style="font-size:var(--text-2xl); font-weight:700;">${escapeHtml(user.first_name)}</h2>
            <div style="color:var(--color-text-muted); margin-top:4px;">${user.age || ''} · ${user.city || ''} · ${user.gender || ''}</div>
            <div style="margin-top:12px; display:flex; gap:8px; justify-content:center; flex-wrap:wrap;">
              <span class="chip">${user.email || ''}</span>
            </div>
          </div>
        </div>

        <div class="card" style="margin-bottom:24px;">
          <div class="card-header">
            <h3 style="font-size:var(--text-lg); font-weight:600;">About</h3>
          </div>
          <div class="card-body">
            <div class="profile-field">
              <span class="profile-field-label">Bio</span>
              <span class="profile-field-value" id="profileBio">Loading...</span>
            </div>
            <div class="profile-field">
              <span class="profile-field-label">Member since</span>
              <span class="profile-field-value" id="memberSince">Loading...</span>
            </div>
          </div>
        </div>

        <div class="card" style="margin-bottom:24px;">
          <div class="card-header" style="display:flex; align-items:center; justify-content:space-between;">
            <h3 style="font-size:var(--text-lg); font-weight:600;">Taste Profile</h3>
            <button class="btn btn-secondary" id="btnEditTastes" style="font-size:var(--text-sm);">Edit</button>
          </div>
          <div class="card-body" id="tasteCategories"></div>
        </div>

        <div class="card" style="margin-bottom:24px;">
          <div class="card-header" style="display:flex; align-items:center; justify-content:space-between;">
            <h3 style="font-size:var(--text-lg); font-weight:600;">Emotional Profile</h3>
            <button class="btn btn-secondary" id="btnEditEmotional" style="font-size:var(--text-sm);">Edit</button>
          </div>
          <div class="card-body" id="emotionalProfile"></div>
        </div>

        <div class="card" style="margin-bottom:24px;">
          <div class="card-header" style="display:flex; align-items:center; justify-content:space-between;">
            <h3 style="font-size:var(--text-lg); font-weight:600;">Preferences</h3>
            <button class="btn btn-secondary" id="btnEditPreferences" style="font-size:var(--text-sm);">Edit</button>
          </div>
          <div class="card-body" id="preferences"></div>
        </div>

        <div class="card">
          <div class="card-body">
            <button class="btn btn-danger btn-block" id="btnDeleteAccount">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="3 6 5 6 21 6"></polyline><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path><line x1="10" y1="11" x2="10" y2="17"></line><line x1="14" y1="11" x2="14" y2="17"></line></svg>
              Delete Account
            </button>
          </div>
        </div>
      </div>
    </div>
  `;
}

export async function bindProfileEvents() {
  const user = store.user;
  if (!user) return;

  // Load full profile data
  try {
    const [profile, emotional, preferences] = await Promise.all([
      api.profile.get().catch(() => null),
      api.emotional.get().catch(() => null),
      api.preferences.get().catch(() => null),
    ]);

    // Bio and member since
    document.getElementById('profileBio').textContent = profile?.bio || 'No bio yet';
    document.getElementById('memberSince').textContent = user.created_at ? new Date(user.created_at).toLocaleDateString() : 'Unknown';

    // Taste categories
    const tasteContainer = document.getElementById('tasteCategories');
    if (profile) {
      const categories = [
        { key: 'music', label: 'Music' },
        { key: 'movies', label: 'Movies' },
        { key: 'books', label: 'Books' },
        { key: 'tv_shows', label: 'TV Shows' },
        { key: 'podcasts', label: 'Podcasts' },
        { key: 'games', label: 'Games' },
        { key: 'food', label: 'Food & Drink' },
        { key: 'travel', label: 'Travel' },
        { key: 'hobbies', label: 'Hobbies' },
        { key: 'values', label: 'Values' },
      ];
      tasteContainer.innerHTML = categories.map(cat => {
        const items = profile[cat.key]?.items || [];
        if (!items.length) return '';
        return `
          <div style="margin-bottom:16px;">
            <div style="font-size:var(--text-sm); font-weight:600; color:var(--color-text-muted); margin-bottom:8px; text-transform:uppercase; letter-spacing:0.5px;">${cat.label}</div>
            <div style="display:flex; flex-wrap:wrap; gap:6px;">
              ${items.slice(0, 10).map(item => `<span class="chip">${escapeHtml(item)}</span>`).join('')}
              ${items.length > 10 ? `<span class="chip" style="color:var(--color-text-subtle);">+${items.length - 10} more</span>` : ''}
            </div>
          </div>
        `;
      }).join('');
    } else {
      tasteContainer.innerHTML = '<p style="color:var(--color-text-muted);">No taste profile yet</p>';
    }

    // Emotional profile (private - only show summary)
    const emotionalContainer = document.getElementById('emotionalProfile');
    if (emotional) {
      let html = '<p style="font-size:var(--text-sm); color:var(--color-text-muted); margin-bottom:12px;">Your emotional profile is <strong>private</strong> and never shown to anyone. It\'s used only for compatibility simulation.</p>';
      if (emotional.easy_situations?.length) {
        html += `<div style="margin-bottom:12px;"><div style="font-size:var(--text-sm); font-weight:600; color:var(--color-text-muted); margin-bottom:8px; text-transform:uppercase; letter-spacing:0.5px;">Easy situations (${emotional.easy_situations.length})</div><div style="display:flex; flex-wrap:wrap; gap:6px;">${emotional.easy_situations.slice(0, 5).map(s => `<span class="chip chip-success">${escapeHtml(s)}</span>`).join('')}</div></div>`;
      }
      if (emotional.hard_situations?.length) {
        html += `<div><div style="font-size:var(--text-sm); font-weight:600; color:var(--color-text-muted); margin-bottom:8px; text-transform:uppercase; letter-spacing:0.5px;">Hard situations (${emotional.hard_situations.length})</div><div style="display:flex; flex-direction:column; gap:6px;">${emotional.hard_situations.slice(0, 3).map(hs => `<span class="chip">${escapeHtml(hs.situation)} — ${hs.trait_rating}/5</span>`).join('')}</div></div>`;
      }
      emotionalContainer.innerHTML = html;
    } else {
      emotionalContainer.innerHTML = '<p style="color:var(--color-text-muted);">No emotional profile yet (optional)</p>';
    }

    // Preferences
    const prefContainer = document.getElementById('preferences');
    if (preferences) {
      prefContainer.innerHTML = `
        <div class="profile-field"><span class="profile-field-label">Age range</span><span class="profile-field-value">${preferences.min_age} – ${preferences.max_age}</span></div>
        <div class="profile-field"><span class="profile-field-label">Genders of interest</span><span class="profile-field-value">${(preferences.genders_of_interest || []).join(', ')}</span></div>
        <div class="profile-field"><span class="profile-field-label">Cities</span><span class="profile-field-value">${(preferences.cities_of_interest || []).join(', ') || 'All'}</span></div>
        <div class="profile-field"><span class="profile-field-label">Max distance</span><span class="profile-field-value">${preferences.max_distance_km ? preferences.max_distance_km + ' km' : 'Any'}</span></div>
      `;
    } else {
      prefContainer.innerHTML = '<p style="color:var(--color-text-muted);">No preferences set</p>';
    }
  } catch (err) {
    showToast('Failed to load profile', 'error');
  }

  // Edit buttons
  document.getElementById('btnEditTastes')?.addEventListener('click', () => router.navigate('onboarding'));
  document.getElementById('btnEditEmotional')?.addEventListener('click', () => router.navigate('onboarding'));
  document.getElementById('btnEditPreferences')?.addEventListener('click', () => router.navigate('settings'));

  // Delete account
  document.getElementById('btnDeleteAccount')?.addEventListener('click', async () => {
    const confirm1 = prompt('Type "DELETE" to confirm account deletion:');
    if (confirm1 !== 'DELETE') return;
    const confirm2 = confirm('This will permanently delete your account, profile, matches, and all data. Continue?');
    if (!confirm2) return;

    try {
      await api.auth.deleteMe();
      store.clearUser();
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      showToast('Account deleted');
      router.navigate('welcome');
    } catch (err) {
      showToast(err.message, 'error');
    }
  });
}

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}