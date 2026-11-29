import { api } from '../api.js';
import { store } from '../store.js';
import { router } from '../router.js';
import { showToast } from '../toast.js';

let currentCandidate = null;
let isSwiping = false;
let startX = 0;
let currentX = 0;
let startTime = 0;

export async function renderSwipe() {
  return `
    <div class="screen active" id="swipeScreen">
      <div class="page" style="padding-bottom: calc(var(--space-8) + 80px);">
        <div id="cardContainer"></div>
        <div class="empty-state" id="emptyState" style="display:none;">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"></path></svg>
          <h3>No one new right now</h3>
          <p>You've seen everyone available. Check back later or invite friends!</p>
          <button class="btn btn-primary" id="btnSeed" style="margin-top:16px; width:auto;">Add Demo Users</button>
        </div>
        <div class="loading" id="loading" style="display:none;">
          <div class="loading-spinner"></div>
          <p>Loading...</p>
        </div>

        <div class="swipe-actions" id="swipeActions" style="display:none;">
          <button class="swipe-btn swipe-btn-left" id="btnLeft" aria-label="Pass (Left arrow)">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="19" y1="12" x2="5" y2="12"></line><polyline points="12 19 5 12 12 5"></polyline></svg>
          </button>
          <button class="swipe-btn swipe-btn-super" id="btnSuper" aria-label="Super Like (Up arrow)" title="Super Like">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M12 2v20M17 7l-5 5-5-5"></path></svg>
          </button>
          <button class="swipe-btn swipe-btn-right" id="btnRight" aria-label="Like (Right arrow)">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="5" y1="12" x2="19" y2="12"></line><polyline points="12 5 19 12 12 19"></polyline></svg>
          </button>
        </div>

        <div class="keyboard-hint" id="keyboardHint">← Pass · → Like · ↑ Super Like</div>
      </div>

      <div class="super-like-tooltip" id="superLikeTooltip" role="tooltip">Super Like — they'll see you first</div>
    </div>
  `;
}

export function bindSwipeEvents() {
  const cardContainer = document.getElementById('cardContainer');
  const emptyState = document.getElementById('emptyState');
  const loading = document.getElementById('loading');
  const swipeActions = document.getElementById('swipeActions');
  const btnLeft = document.getElementById('btnLeft');
  const btnRight = document.getElementById('btnRight');
  const btnSuper = document.getElementById('btnSuper');
  const btnSeed = document.getElementById('btnSeed');
  const keyboardHint = document.getElementById('keyboardHint');
  const superLikeTooltip = document.getElementById('superLikeTooltip');

  function showLoading(show) {
    loading.style.display = show ? 'flex' : 'none';
    cardContainer.style.display = show ? 'none' : 'block';
    swipeActions.style.display = show ? 'none' : 'flex';
    emptyState.style.display = 'none';
  }

  function enableButtons() {
    btnLeft.disabled = false;
    btnRight.disabled = false;
    btnSuper.disabled = false;
  }

  function disableButtons() {
    btnLeft.disabled = true;
    btnRight.disabled = true;
    btnSuper.disabled = true;
  }

  async function loadFeed() {
    showLoading(true);
    try {
      console.log('Loading feed...');
      const feed = await api.feed.get({ limit: 1 });
      console.log('Feed response:', JSON.stringify(feed, null, 2));
      showLoading(false);
      if (feed.items?.length > 0) {
        renderCard(feed.items[0]);
        emptyState.style.display = 'none';
      } else {
        console.log('Feed empty, showing empty state');
        cardContainer.innerHTML = '';
        emptyState.style.display = 'flex';
        swipeActions.style.display = 'none';
      }
    } catch (err) {
      console.error('Feed load error:', err);
      showLoading(false);
      showToast('Failed to load feed', 'error');
      emptyState.style.display = 'flex';
    }
  }

  function renderCard(candidate) {
    currentCandidate = candidate;
    const user = candidate.user;
    const profile = candidate.profile;
    const isProvisional = candidate.is_provisional;
    const score = candidate.simulation_score ?? candidate.taste_score;
    const sharedItems = candidate.match_reasons || [];

    const sharedHtml = (profile.music?.items?.slice(0, 3) || [])
      .concat(profile.movies?.items?.slice(0, 2) || [])
      .concat(profile.games?.items?.slice(0, 2) || [])
      .concat(profile.books?.items?.slice(0, 2) || [])
      .filter(Boolean)
      .slice(0, 6)
      .map(item => `<span class="chip chip-primary">${escapeHtml(item)}</span>`)
      .join('');

    const starters = [
      `What's your favorite ${profile.music?.items?.[0] || 'song'} lately?`,
      `I see you like ${profile.movies?.items?.[0] || profile.games?.items?.[0] || 'that'} — what got you into it?`,
      `Best ${profile.travel?.items?.[0] || 'trip'} you've ever taken?`,
      `If you could master any skill instantly, what would it be?`,
      `What's a small thing that made your day recently?`,
    ];
    const starter = starters[Math.floor(Math.random() * starters.length)];

    const initials = user.first_name?.charAt(0).toUpperCase() || '?';

    cardContainer.innerHTML = `
      <div class="swipe-card" id="swipeCard" role="button" tabindex="0" aria-label="${escapeHtml(user.first_name)}, ${user.age}, ${Math.round(score)}% match">
        <div class="swipe-card-image" style="background: linear-gradient(135deg, var(--color-accent-light) 0%, var(--color-bg-muted) 100%); display:flex; align-items:center; justify-content:center; color:var(--color-text-muted); font-size:64px; font-weight:700;">${initials}</div>
        <div class="swipe-card-content">
          <div class="swipe-card-header">
            <div>
              <h2 class="swipe-card-name">${escapeHtml(user.first_name)}<span class="swipe-card-age">${user.age}</span></h2>
              <div style="font-size:var(--text-sm); color:var(--color-text-muted); margin-top:4px;">${escapeHtml(user.city)} · ${escapeHtml(user.gender)}</div>
            </div>
            <span class="swipe-card-match">${Math.round(score)}% match</span>
          </div>
          ${profile.bio ? `<p class="swipe-card-bio">${escapeHtml(profile.bio)}</p>` : ''}
          ${sharedHtml ? `<div class="swipe-card-chips">${sharedHtml}</div>` : ''}
          <div class="swipe-card-starter">💬 ${escapeHtml(starter)}</div>
        </div>
      </div>
    `;

    enableButtons();
    setupSwipeGesture();
  }

  function setupSwipeGesture() {
    const card = document.getElementById('swipeCard');
    if (!card) return;

    let isDragging = false;

    const handleStart = (clientX) => {
      if (isSwiping) return;
      isDragging = true;
      startX = clientX;
      currentX = 0;
      startTime = Date.now();
      card.style.transition = 'none';
      card.style.willChange = 'transform';
    };

    const handleMove = (clientX) => {
      if (!isDragging || isSwiping) return;
      currentX = clientX - startX;
      const maxSwipe = window.innerWidth * 0.4;
      const clampedX = Math.max(-maxSwipe, Math.min(maxSwipe, currentX));
      const rotation = clampedX / maxSwipe * 25;
      card.style.transform = `translateX(${clampedX}px) rotate(${rotation}deg)`;

      if (Math.abs(clampedX) > 60) {
        card.style.boxShadow = clampedX > 0 ? '0 12px 40px rgba(16, 185, 129, 0.3)' : '0 12px 40px rgba(239, 68, 68, 0.3)';
      }
    };

    const handleEnd = () => {
      if (!isDragging || isSwiping) return;
      isDragging = false;
      card.style.transition = 'transform 0.3s cubic-bezier(0.16, 1, 0.3, 1)';
      card.style.willChange = 'auto';

      const threshold = window.innerWidth * 0.25;
      const velocity = Math.abs(currentX) / (Date.now() - startTime);
      const shouldSwipe = Math.abs(currentX) > threshold || velocity > 0.5;

      if (shouldSwipe && Math.abs(currentX) > 60) {
        const direction = currentX > 0 ? 'right' : 'left';
        animateSwipe(direction);
      } else {
        card.style.transform = '';
        card.style.boxShadow = '';
      }
    };

    card.addEventListener('mousedown', (e) => handleStart(e.clientX));
    card.addEventListener('touchstart', (e) => handleStart(e.touches[0].clientX), { passive: true });

    window.addEventListener('mousemove', (e) => handleMove(e.clientX));
    window.addEventListener('touchmove', (e) => handleMove(e.touches[0].clientX), { passive: true });

    window.addEventListener('mouseup', handleEnd);
    window.addEventListener('touchend', handleEnd);
  }

  function animateSwipe(direction) {
    isSwiping = true;
    disableButtons();
    const card = document.getElementById('swipeCard');
    if (!card) return;

    card.classList.add(`swiping-${direction}`);

    setTimeout(() => {
      swipe(direction);
    }, 250);
  }

  async function swipe(direction) {
    if (!currentCandidate) return;

    try {
      const result = await api.swipe.swipe({
        swiped_user_id: currentCandidate.user.id,
        direction,
      });

      if (result.is_match) {
        showToast(`🎉 It's a match with ${result.match?.other_user?.first_name || 'someone'}!`, 'success');
        setTimeout(() => router.navigate('matches'), 1500);
      } else {
        loadFeed();
      }
    } catch (err) {
      showToast(err.message, 'error');
      const card = document.getElementById('swipeCard');
      if (card) {
        card.classList.remove(`swiping-${direction}`);
        card.style.transform = '';
        card.style.boxShadow = '';
      }
      enableButtons();
      isSwiping = false;
    }
  }

  btnLeft?.addEventListener('click', () => animateSwipe('left'));
  btnRight?.addEventListener('click', () => animateSwipe('right'));
  btnSuper?.addEventListener('click', () => animateSwipe('super'));
  btnSeed?.addEventListener('click', async () => {
    btnSeed.disabled = true;
    btnSeed.textContent = 'Adding...';
    try {
      await api.seed(30);
      showToast('Added demo users!');
      loadFeed();
    } catch (err) {
      showToast(err.message, 'error');
    } finally {
      btnSeed.disabled = false;
      btnSeed.textContent = 'Add Demo Users';
    }
  });

  // Super like tooltip
  btnSuper?.addEventListener('mouseenter', () => superLikeTooltip.classList.add('show'));
  btnSuper?.addEventListener('mouseleave', () => superLikeTooltip.classList.remove('show'));
  btnSuper?.addEventListener('touchstart', () => superLikeTooltip.classList.add('show'), { passive: true });
  btnSuper?.addEventListener('touchend', () => setTimeout(() => superLikeTooltip.classList.remove('show'), 2000));

  // Keyboard support
  document.addEventListener('keydown', (e) => {
    if (router.currentScreen !== 'swipe') return;
    if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') return;
    if (isSwiping) return;
    if (e.key === 'ArrowLeft') animateSwipe('left');
    else if (e.key === 'ArrowRight') animateSwipe('right');
    else if (e.key === 'ArrowUp') animateSwipe('super');
  });

  loadFeed();
}

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}