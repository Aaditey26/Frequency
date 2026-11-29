import { api } from '../api.js';
import { store } from '../store.js';
import { router } from '../router.js';
// Use window.showToast which is initialized in main.js with the toast element
const showToast = (message, type = 'success') => window.showToast?.(message, type);

const TASTE_CATEGORIES = [
  { key: 'music', label: 'Music', hint: 'Artists, genres, albums, songs' },
  { key: 'movies', label: 'Movies', hint: 'Films, directors, franchises' },
  { key: 'books', label: 'Books', hint: 'Authors, series, genres' },
  { key: 'tv_shows', label: 'TV Shows', hint: 'Series, streaming shows' },
  { key: 'podcasts', label: 'Podcasts', hint: 'Shows, hosts, topics' },
  { key: 'games', label: 'Games', hint: 'Video games, board games' },
  { key: 'food', label: 'Food & Drink', hint: 'Cuisines, dishes, restaurants' },
  { key: 'travel', label: 'Travel', hint: 'Destinations, trip styles' },
  { key: 'hobbies', label: 'Hobbies', hint: 'Activities, crafts, interests' },
  { key: 'values', label: 'Values', hint: 'What matters to you' },
];

const WEIGHT_OPTIONS = [
  { value: 1, label: 'Nice to have' },
  { value: 2, label: 'Somewhat important' },
  { value: 3, label: 'Important' },
  { value: 4, label: 'Very important' },
  { value: 5, label: 'Essential' },
];

let onboardingData = {
  about: { first_name: '', bio: '' },
  photos: [],
  tastes: {},
  emotional: {
    easy_situations: [],
    hard_situations: [],
  },
};

let currentStep = 0;
const steps = ['about', 'photos', 'tastes', 'emotional'];

export async function renderOnboarding() {
  onboardingData = {
    about: { first_name: '', bio: '' },
    photos: [],
    tastes: {},
    emotional: { easy_situations: [], hard_situations: [] },
  };
  currentStep = 0;

  const user = store.user;
  if (user?.first_name) onboardingData.about.first_name = user.first_name;

  try {
    const profile = await api.profile.get();
    if (profile) {
      TASTE_CATEGORIES.forEach(cat => {
        if (profile[cat.key]?.items?.length) {
          onboardingData.tastes[cat.key] = profile[cat.key].items.map((item, i) => ({
            name: item,
            weight: profile[cat.key]?.weights?.[item] || 3,
          }));
        }
      });
    }
  } catch {}

  try {
    const emotional = await api.emotional.get();
    if (emotional) {
      onboardingData.emotional.easy_situations = emotional.easy_situations || [];
      onboardingData.emotional.hard_situations = emotional.hard_situations || [];
    }
  } catch {}

  return `
    <div class="screen active" id="onboardingScreen">
      <div class="page">
        <div class="onboarding-progress" role="progressbar" aria-valuenow="1" aria-valuemin="1" aria-valuemax="4" aria-label="Onboarding progress">
          <div class="onboarding-progress-step active" data-step="0"></div>
          <div class="onboarding-progress-step" data-step="1"></div>
          <div class="onboarding-progress-step" data-step="2"></div>
          <div class="onboarding-progress-step" data-step="3"></div>
        </div>

        <div class="onboarding-step active" data-step="0" id="stepAbout">
          <h2 class="onboarding-title">About You</h2>
          <p class="onboarding-subtitle">Help others get to know you. You can update this later.</p>
          <form id="aboutForm">
            <div class="input-group">
              <label class="input-label" for="firstName">First Name</label>
              <input type="text" id="firstName" name="first_name" value="${escapeHtml(onboardingData.about.first_name)}" maxlength="50" required autocomplete="given-name">
            </div>
            <div class="input-group">
              <label class="input-label" for="bio">Short Bio</label>
              <textarea id="bio" name="bio" rows="4" placeholder="A few words about yourself..." maxlength="300" autocomplete="off">${escapeHtml(onboardingData.about.bio)}</textarea>
              <p class="input-hint"><span id="bioCount">${onboardingData.about.bio.length}</span>/300 characters</p>
            </div>
          </form>
        </div>

        <div class="onboarding-step" data-step="1" id="stepPhotos">
          <h2 class="onboarding-title">Photos</h2>
          <p class="onboarding-subtitle">Add at least one photo. Profiles with photos get 3x more matches.</p>
          <div class="photo-grid" id="photoGrid">
            <button type="button" class="photo-slot add-photo" id="addPhotoBtn" aria-label="Add photo">
              <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="5" x2="12" y2="19"></line><line x1="5" y1="12" x2="19" y2="12"></line></svg>
              <span>Add Photo</span>
            </button>
          </div>
          <input type="file" id="photoInput" accept="image/*" capture="environment" style="display:none;" multiple>
        </div>

        <div class="onboarding-step" data-step="2" id="stepTastes">
          <h2 class="onboarding-title">Your Tastes</h2>
          <p class="onboarding-subtitle">Add things you love. For each, pick how much it matters — this shapes your matches.</p>
          <div id="tasteCategories">
            ${TASTE_CATEGORIES.map((cat, i) => `
              <div class="taste-category" data-category="${cat.key}">
                <div class="taste-category-header">
                  <span class="taste-category-title">${cat.label}</span>
                  <span class="taste-category-hint">${cat.hint}</span>
                </div>
                <div class="taste-tags" id="tags-${cat.key}" data-category="${cat.key}" role="list" aria-label="${cat.label} items">
                  ${(onboardingData.tastes[cat.key] || []).map((item, idx) => `
                    <span class="taste-tag selected" data-name="${escapeHtml(item.name)}" data-weight="${item.weight}" role="listitem">
                      ${escapeHtml(item.name)}
                      <span class="taste-tag-remove" data-category="${cat.key}" data-name="${escapeHtml(item.name)}" aria-label="Remove ${escapeHtml(item.name)}">
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>
                      </span>
                    </span>
                  `).join('')}
                </div>
                <div class="taste-input-row">
                  <div class="taste-input input-group" style="margin-bottom:0; flex:1;">
                    <input type="text" class="taste-input-field" placeholder="Add ${cat.label.toLowerCase()}..." data-category="${cat.key}" aria-label="Add ${cat.label.toLowerCase()}">
                  </div>
                  <select class="weight-select input-group" style="margin-bottom:0;" data-category="${cat.key}" aria-label="How much this matters">
                    ${WEIGHT_OPTIONS.map(w => `<option value="${w.value}" ${w.value === 3 ? 'selected' : ''}>${w.label}</option>`).join('')}
                  </select>
                </div>
              </div>
            `).join('')}
          </div>
        </div>

        <div class="onboarding-step" data-step="3" id="stepEmotional">
          <h2 class="onboarding-title">What Helps You</h2>
          <p class="onboarding-subtitle">Optional — these answers are <strong>private</strong> and <strong>never shown to anyone</strong>. They only improve match quality.</p>

          <div class="privacy-note" role="note">
            <svg class="privacy-note-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path></svg>
            <div class="privacy-note-text">Your answers here are <strong>only used for compatibility simulation</strong>. No other user will ever see them — not your matches, not anyone. You can skip any question.</div>
          </div>

          <div class="emotional-question">
            <label class="emotional-question-label">Things I find easy / energizing</label>
            <p class="emotional-question-hint">Situations where you feel comfortable, confident, or recharged. Examples: "Deep 1-on-1 conversations", "Planning trips with friends", "Learning something new alone", "Hosting dinner parties".</p>
            <div class="taste-tags" id="easyTags" role="list" aria-label="Easy situations">
              ${onboardingData.emotional.easy_situations.map(s => `
                <span class="taste-tag selected" data-name="${escapeHtml(s)}" role="listitem">${escapeHtml(s)}<span class="taste-tag-remove" data-type="easy" data-name="${escapeHtml(s)}" aria-label="Remove ${escapeHtml(s)}"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg></span></span>
              `).join('')}
            </div>
            <div class="taste-input-row">
              <div class="taste-input input-group" style="margin-bottom:0; flex:1;">
                <input type="text" class="taste-input-field" id="easyInput" placeholder="Add an easy situation..." aria-label="Add an easy situation">
              </div>
            </div>
          </div>

          <div class="emotional-question">
            <label class="emotional-question-label">Things I find hard / draining</label>
            <p class="emotional-question-hint">Situations that stress you out or take energy. For each, say how hard (1–5) and what helps. Examples: "Large parties — 4 — Having a quiet corner to recharge", "Conflict with partner — 5 — Taking 20 min space then checking in gently".</p>
            <div id="hardSituations">
              ${onboardingData.emotional.hard_situations.map((hs, idx) => `
                <div class="hard-situation" data-index="${idx}">
                  <div class="hard-situation-header">
                    <input type="text" class="hard-situation-input input-group" style="margin-bottom:0; flex:1;" value="${escapeHtml(hs.situation)}" placeholder="Situation (e.g., Large parties)" aria-label="Hard situation">
                    <button type="button" class="hard-situation-remove" data-index="${idx}" aria-label="Remove this situation"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg></button>
                  </div>
                  <div class="hard-situation-row">
                    <div class="taste-input input-group" style="margin-bottom:0; flex:1;">
                      <input type="number" class="hard-trait-input" min="1" max="5" value="${hs.trait_rating}" placeholder="How hard (1–5)" aria-label="How hard (1-5)">
                    </div>
                    <div class="taste-input input-group" style="margin-bottom:0; flex:2;">
                      <input type="text" class="hard-helps-input" value="${escapeHtml(hs.what_helps)}" placeholder="What helps (e.g., Having a quiet corner)" aria-label="What helps">
                    </div>
                  </div>
                </div>
              `).join('')}
            </div>
            <button type="button" class="btn btn-secondary" id="addHardBtn" style="width:auto;">+ Add another</button>
          </div>
        </div>

        <div style="display:flex; gap:12px; margin-top:24px; padding-top:16px; border-top:1px solid var(--color-border);">
          <button type="button" class="btn btn-secondary" id="btnBack" style="flex:1;">Back</button>
          <button type="button" class="btn btn-primary" id="btnNext" style="flex:1;">Next</button>
        </div>
      </div>
    </div>
  `;
}

export function bindOnboardingEvents() {
  const stepsEls = document.querySelectorAll('.onboarding-step');
  const progressSteps = document.querySelectorAll('.onboarding-progress-step');
  const btnBack = document.getElementById('btnBack');
  const btnNext = document.getElementById('btnNext');
  const bioInput = document.getElementById('bio');
  const bioCount = document.getElementById('bioCount');

  function showStep(step) {
    currentStep = step;
    stepsEls.forEach((el, i) => {
      if (i === step) {
        el.classList.add('active');
        el.style.display = 'block';
      } else {
        el.classList.remove('active');
        el.style.display = 'none';
      }
    });
    progressSteps.forEach((el, i) => {
      el.classList.toggle('active', i === step);
      el.classList.toggle('complete', i < step);
    });
    btnBack.style.display = step === 0 ? 'none' : 'inline-flex';
    btnNext.textContent = step === steps.length - 1 ? 'Finish' : 'Next';
    document.querySelector('.onboarding-progress').setAttribute('aria-valuenow', step + 1);
  }

  function collectStepData(step) {
    const stepId = steps[step];
    if (stepId === 'about') {
      onboardingData.about.first_name = document.getElementById('firstName').value.trim();
      onboardingData.about.bio = document.getElementById('bio').value.trim();
    } else if (stepId === 'tastes') {
      document.querySelectorAll('.taste-tag.selected').forEach(tag => {
        const cat = tag.dataset.category;
        if (!onboardingData.tastes[cat]) onboardingData.tastes[cat] = [];
        const existing = onboardingData.tastes[cat].find(t => t.name === tag.dataset.name);
        if (!existing) {
          onboardingData.tastes[cat].push({
            name: tag.dataset.name,
            weight: parseInt(tag.dataset.weight),
          });
        }
      });
    } else if (stepId === 'emotional') {
      onboardingData.emotional.easy_situations = Array.from(document.querySelectorAll('#easyTags .taste-tag.selected')).map(t => t.dataset.name);
      onboardingData.emotional.hard_situations = [];
      document.querySelectorAll('.hard-situation').forEach(el => {
        const situationInput = el.querySelector('.hard-situation-input');
        const traitInput = el.querySelector('.hard-trait-input');
        const helpsInput = el.querySelector('.hard-helps-input');
        if (!situationInput || !traitInput || !helpsInput) return;
        const situation = situationInput.value.trim();
        const trait = parseInt(traitInput.value) || 3;
        const helps = helpsInput.value.trim();
        if (situation) onboardingData.emotional.hard_situations.push({ situation, trait_rating: trait, what_helps: helps });
      });
    }
  }

  async function validateStep(step) {
    if (step === 0) {
      const name = document.getElementById('firstName').value.trim();
      if (!name) { showToast('Please enter your name', 'error'); return false; }
    }
    return true;
  }

  btnNext.addEventListener('click', async () => {
    console.log('btnNext clicked, currentStep:', currentStep);
    if (!(await validateStep(currentStep))) return;
    collectStepData(currentStep);

    if (currentStep < steps.length - 1) {
      showStep(currentStep + 1);
    } else {
      console.log('Last step, calling saveOnboarding...');
      await saveOnboarding();
    }
  });

  btnBack.addEventListener('click', () => {
    collectStepData(currentStep);
    if (currentStep > 0) showStep(currentStep - 1);
  });

  if (bioInput && bioCount) {
    bioInput.addEventListener('input', () => bioCount.textContent = bioInput.value.length);
  }

  // Photo upload
  const addPhotoBtn = document.getElementById('addPhotoBtn');
  const photoInput = document.getElementById('photoInput');
  const photoGrid = document.getElementById('photoGrid');

  addPhotoBtn?.addEventListener('click', () => photoInput?.click());
  photoInput?.addEventListener('change', (e) => {
    Array.from(e.target.files).forEach(file => {
      if (file.type.startsWith('image/')) {
        const reader = new FileReader();
        reader.onload = (ev) => {
          const slot = document.createElement('div');
          slot.className = 'photo-slot';
          slot.innerHTML = `<img src="${ev.target.result}" alt="Profile photo"><button type="button" class="photo-remove" aria-label="Remove photo"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg></button>`;
          slot.querySelector('.photo-remove').addEventListener('click', () => slot.remove());
          photoGrid.insertBefore(slot, addPhotoBtn);
        };
        reader.readAsDataURL(file);
      }
    });
    photoInput.value = '';
  });

  // Taste tags
  document.querySelectorAll('.taste-input-field').forEach(input => {
    input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') {
        e.preventDefault();
        const category = input.dataset.category;
        const weight = document.querySelector(`.weight-select[data-category="${category}"]`).value;
        const name = input.value.trim();
        if (!name) return;
        addTasteTag(category, name, weight);
        input.value = '';
      }
    });
  });

  document.querySelectorAll('.taste-tag-remove[data-category]').forEach(btn => {
    btn.addEventListener('click', () => {
      const category = btn.dataset.category;
      const name = btn.dataset.name;
      document.querySelector(`.taste-tag[data-category="${category}"][data-name="${name}"]`)?.remove();
    });
  });

  // Easy situations
  const easyInput = document.getElementById('easyInput');
  easyInput?.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') {
      e.preventDefault();
      const name = easyInput.value.trim();
      if (!name) return;
      addEasyTag(name);
      easyInput.value = '';
    }
  });

  document.querySelectorAll('.taste-tag-remove[data-type="easy"]').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelector(`.taste-tag[data-name="${btn.dataset.name}"]`)?.remove();
    });
  });

  // Hard situations
  const addHardBtn = document.getElementById('addHardBtn');
  const hardSituations = document.getElementById('hardSituations');
  let hardIndex = document.querySelectorAll('.hard-situation').length;

  addHardBtn?.addEventListener('click', () => {
    const div = document.createElement('div');
    div.className = 'hard-situation';
    div.dataset.index = hardIndex;
    div.innerHTML = `
      <div class="hard-situation-header">
        <input type="text" class="hard-situation-input input-group" style="margin-bottom:0; flex:1;" placeholder="Situation (e.g., Large parties)" aria-label="Hard situation">
        <button type="button" class="hard-situation-remove" data-index="${hardIndex}" aria-label="Remove this situation"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg></button>
      </div>
      <div class="hard-situation-row">
        <div class="taste-input input-group" style="margin-bottom:0; flex:1;">
          <input type="number" class="hard-trait-input" min="1" max="5" value="3" placeholder="How hard (1–5)" aria-label="How hard (1-5)">
        </div>
        <div class="taste-input input-group" style="margin-bottom:0; flex:2;">
          <input type="text" class="hard-helps-input" placeholder="What helps (e.g., Having a quiet corner)" aria-label="What helps">
        </div>
      </div>
    `;
    hardSituations.appendChild(div);
    div.querySelector('.hard-situation-remove').addEventListener('click', () => div.remove());
    hardIndex++;
  });

  document.querySelectorAll('.hard-situation-remove').forEach(btn => {
    btn.addEventListener('click', () => btn.closest('.hard-situation')?.remove());
  });

  showStep(0);
}

function addTasteTag(category, name, weight) {
  const container = document.getElementById(`tags-${category}`);
  if (container.querySelector(`[data-name="${escapeHtml(name)}"]`)) return;
  const tag = document.createElement('span');
  tag.className = 'taste-tag selected';
  tag.dataset.category = category;
  tag.dataset.name = name;
  tag.dataset.weight = weight;
  tag.innerHTML = `${escapeHtml(name)}<span class="taste-tag-remove" data-category="${category}" data-name="${escapeHtml(name)}" aria-label="Remove ${escapeHtml(name)}"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg></span>`;
  container.appendChild(tag);
  tag.querySelector('.taste-tag-remove').addEventListener('click', () => tag.remove());
}

function addEasyTag(name) {
  const container = document.getElementById('easyTags');
  if (container.querySelector(`[data-name="${escapeHtml(name)}"]`)) return;
  const tag = document.createElement('span');
  tag.className = 'taste-tag selected';
  tag.dataset.name = name;
  tag.innerHTML = `${escapeHtml(name)}<span class="taste-tag-remove" data-type="easy" data-name="${escapeHtml(name)}" aria-label="Remove ${escapeHtml(name)}"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg></span>`;
  container.appendChild(tag);
  tag.querySelector('.taste-tag-remove').addEventListener('click', () => tag.remove());
}

async function saveOnboarding() {
  const btnNext = document.getElementById('btnNext');
  btnNext.disabled = true;
  btnNext.textContent = 'Saving...';

  try {
    console.log('=== saveOnboarding START ===');
    console.log('onboardingData:', JSON.stringify(onboardingData, null, 2));

    // Update profile (about)
    console.log('Calling api.profile.create...');
    await api.profile.create({
      ...onboardingData.about,
      // Taste dimensions will be saved via profile update
    });
    console.log('Profile created');

    // Save tastes
    for (const [category, items] of Object.entries(onboardingData.tastes)) {
      const tasteData = {
        [category]: {
          items: items.map(i => i.name),
          weights: Object.fromEntries(items.map(i => [i.name, i.weight])),
        }
      };
      console.log('Saving taste category:', category, tasteData);
      await api.profile.update(tasteData);
    }
    console.log('Tastes saved');

    // Save emotional
    if (onboardingData.emotional.easy_situations.length || onboardingData.emotional.hard_situations.length) {
      console.log('Saving emotional data:', onboardingData.emotional);
      try {
        await api.emotional.create(onboardingData.emotional);
        console.log('Emotional create API call completed');
      } catch (emotionalErr) {
        console.error('Emotional create ERROR:', emotionalErr);
        throw emotionalErr;
      }
    }
    console.log('Emotional saved');

    // Update preferences (basic) - preferences already created during quick start
    console.log('Updating preferences...');
    await api.preferences.update({
      min_age: 18,
      max_age: 99,
      genders_of_interest: ['everyone'],
    });
    console.log('Preferences updated');

    showToast('Profile saved! Finding your matches...');
    console.log('=== saveOnboarding END, navigating to swipe ===');
    // Navigate directly - router.navigate is async and will await the screen render
    try {
      await router.navigate('swipe');
      console.log('Navigation to swipe completed');
    } catch (navErr) {
      console.error('Navigation error:', navErr);
      showToast('Profile saved but navigation failed', 'error');
    }
  } catch (err) {
    console.error('=== Onboarding save ERROR ===:', err);
    console.error('Error stack:', err.stack);
    showToast(err.message, 'error');
  } finally {
    btnNext.disabled = false;
    btnNext.textContent = 'Finish';
  }
}

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}