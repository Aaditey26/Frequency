import { api } from '../api.js';
import { store } from '../store.js';
import { router } from '../router.js';
import { showToast } from '../toast.js';

export async function renderMatchDetail() {
  const matchId = router.params.matchId;
  if (!matchId) {
    router.navigate('matches');
    return '';
  }

  return `
    <div class="screen active" id="matchDetailScreen">
      <div class="page">
        <div id="matchDetailContent">
          <div class="loading" style="display:flex; flex-direction:column; align-items:center; justify-content:center; padding:60px 20px;">
            <div class="loading-spinner"></div>
            <p>Loading match...</p>
          </div>
        </div>
      </div>
    </div>
  `;
}

export async function bindMatchDetailEvents() {
  const matchId = router.params.matchId;
  const content = document.getElementById('matchDetailContent');

  if (!matchId) {
    router.navigate('matches');
    return;
  }

  async function loadMatch() {
    try {
      const match = await api.matches.get(matchId);
      renderMatch(match);
    } catch (err) {
      content.innerHTML = `
        <div class="empty-state">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>
          <h3>Could not load match</h3>
          <p>${err.message}</p>
          <button class="btn btn-primary" id="btnBackMatches" style="margin-top:16px; width:auto;">Back to Matches</button>
        </div>
      `;
      document.getElementById('btnBackMatches')?.addEventListener('click', () => router.navigate('matches'));
    }
  }

  function renderMatch(match) {
    const user = match.user;
    const profile = match.profile;
    const score = match.simulation_score ?? match.taste_score;
    const isProvisional = match.simulation_score === undefined || match.simulation_score === null;

    const sharedItems = [];
    TASTE_KEYS.forEach(key => {
      const myItems = profile[key]?.items || [];
      myItems.forEach(item => {
        if (!sharedItems.includes(item)) sharedItems.push(item);
      });
    });

    const sharedHtml = sharedItems.slice(0, 8).map(item => `<span class="chip chip-primary">${escapeHtml(item)}</span>`).join('');

    const starter = `What's something you've been really into lately?`;

    content.innerHTML = `
      <div class="card">
        <div class="card-header">
          <div style="display:flex; align-items:center; gap:16px;">
            <div class="avatar avatar-xl">${escapeHtml(user.first_name.charAt(0).toUpperCase())}</div>
            <div>
              <h2 style="font-size:var(--text-2xl); font-weight:700;">${escapeHtml(user.first_name)}<span style="font-weight:500; color:var(--color-text-muted); margin-left:8px;">${user.age}</span></h2>
              <div style="color:var(--color-text-muted); margin-top:4px;">${escapeHtml(user.city)} · ${escapeHtml(user.gender)}</div>
            </div>
          </div>
        </div>
        <div class="card-body">
          <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:16px; padding-bottom:16px; border-bottom:1px solid var(--color-border);">
            <span class="badge badge-match">${Math.round(score)}% ${isProvisional ? '(taste)' : 'match'}</span>
            <span style="font-size:var(--text-sm); color:var(--color-text-muted);">Matched ${formatDate(match.matched_at)}</span>
          </div>

          ${profile.bio ? `<p style="margin-bottom:20px; line-height:var(--leading-relaxed);">${escapeHtml(profile.bio)}</p>` : ''}

          ${sharedHtml ? `
            <div style="margin-bottom:20px;">
              <div style="font-size:var(--text-sm); font-weight:600; color:var(--color-text-muted); margin-bottom:12px; text-transform:uppercase; letter-spacing:0.5px;">Shared interests</div>
              <div style="display:flex; flex-wrap:wrap; gap:8px;">${sharedHtml}</div>
            </div>
          ` : ''}

          <div style="padding:16px; background:var(--color-bg-muted); border:1px solid var(--color-border); border-radius:var(--radius-md); margin-bottom:20px;">
            <div style="font-size:var(--text-sm); font-weight:600; color:var(--color-text-muted); margin-bottom:8px; text-transform:uppercase; letter-spacing:0.5px;">Conversation starter</div>
            <p style="font-size:var(--text-base); color:var(--color-text);">"${escapeHtml(starter)}"</p>
          </div>

          <div style="display:flex; gap:12px;">
            <button class="btn btn-primary btn-block" id="btnMessage" style="flex:1;">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path></svg>
              Message
            </button>
            <button class="btn btn-outline" id="btnUnmatch" style="flex:1;" aria-label="Unmatch">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"></path></svg>
              Unmatch
            </button>
            <button class="btn btn-outline" id="btnBlock" style="flex:1;" aria-label="Block or report">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="12" cy="12" r="10"/><line x1="4.93" y1="4.93" x2="19.07" y2="19.07"/></svg>
              Block
            </button>
          </div>
        </div>
      </div>
    `;

    document.getElementById('btnMessage')?.addEventListener('click', () => {
      showToast('Messaging coming soon!', 'info');
    });

    document.getElementById('btnUnmatch')?.addEventListener('click', async () => {
      if (confirm('Unmatch? You won\'t see each other again.')) {
        try {
          await api.matches.unmatch(matchId);
          showToast('Unmatched');
          router.navigate('matches');
        } catch (err) {
          showToast(err.message, 'error');
        }
      }
    });

    document.getElementById('btnBlock')?.addEventListener('click', async () => {
      const reason = prompt('Why are you blocking? (optional)');
      try {
        await api.block.block({ blocked_user_id: user.id, reason: reason || '' });
        showToast('User blocked');
        router.navigate('matches');
      } catch (err) {
        showToast(err.message, 'error');
      }
    });
  }

  loadMatch();
}

const TASTE_KEYS = ['music', 'movies', 'books', 'tv_shows', 'podcasts', 'games', 'food', 'travel', 'hobbies', 'values'];

function formatDate(isoString) {
  const date = new Date(isoString);
  const now = new Date();
  const diff = now - date;
  const days = Math.floor(diff / 86400000);
  if (days === 0) return 'today';
  if (days === 1) return 'yesterday';
  if (days < 7) return `${days} days ago`;
  return date.toLocaleDateString();
}

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}