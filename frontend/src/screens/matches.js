import { api } from '../api.js';
import { store } from '../store.js';
import { router } from '../router.js';
import { showToast } from '../toast.js';

export async function renderMatches() {
  return `
    <div class="screen active" id="matchesScreen">
      <div class="page">
        <div class="page-header">
          <h1 class="page-title">Matches</h1>
        </div>
        <div id="matchesContainer"></div>
        <div class="empty-state" id="emptyState" style="display:none;">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"></path></svg>
          <h3>No matches yet</h3>
          <p>Start swiping to find people who get you. When you both like each other, you'll match.</p>
        </div>
      </div>
    </div>
  `;
}

export async function bindMatchesEvents() {
  const container = document.getElementById('matchesContainer');
  const emptyState = document.getElementById('emptyState');

  async function loadMatches() {
    try {
      const response = await api.matches.list();
      const matches = response.matches || [];

      if (matches.length === 0) {
        container.innerHTML = '';
        emptyState.style.display = 'flex';
        return;
      }

      emptyState.style.display = 'none';
      container.innerHTML = matches.map(match => `
        <a href="#matchDetail?matchId=${match.id}" class="match-item" data-match-id="${match.id}">
          <div class="match-item-avatar">
            <div class="avatar">${escapeHtml(match.other_user.first_name.charAt(0).toUpperCase())}</div>
            <span class="match-item-badge">${Math.round(match.compatibility_score)}%</span>
          </div>
          <div class="match-item-info">
            <div class="match-item-name">${escapeHtml(match.other_user.first_name)}</div>
            <div class="match-item-meta">
              <span class="match-item-score">${match.other_user.age} · ${escapeHtml(match.other_user.city)}</span>
              <span class="match-item-score">${Math.round(match.compatibility_score)}% match</span>
            </div>
            <div class="match-item-chips" id="chips-${match.id}"></div>
          </div>
        </a>
      `).join('');

      // Load shared items for each match
      for (const match of matches) {
        try {
          const preview = await api.feed.preview(match.other_user.id);
          const profile = preview.profile;
          const chips = (profile.music?.items?.slice(0, 2) || [])
            .concat(profile.movies?.items?.slice(0, 1) || [])
            .concat(profile.games?.items?.slice(0, 1) || [])
            .filter(Boolean)
            .slice(0, 4)
            .map(item => `<span class="chip match-item-chip">${escapeHtml(item)}</span>`)
            .join('');
          document.getElementById(`chips-${match.id}`).innerHTML = chips;
        } catch {}
      }
    } catch (err) {
      showToast('Failed to load matches', 'error');
    }
  }

  loadMatches();
}

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}