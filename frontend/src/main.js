import { api } from './api.js';
import { router } from './router.js';
import { store } from './store.js';
import { registerSW } from './sw-register.js';
import { renderScreen } from './screens/index.js';
import { showToast } from './toast.js';

export async function init() {
  eval("console.log('main.js init() CALLED')");
  eval("console.log('document.readyState:', document.readyState)");

  // Capture any unhandled errors
  window.moduleErrors = [];
  window.allConsoleLogs = [];
  const originalLog = console.log;
  console.log = (...args) => {
    window.allConsoleLogs.push(args.map(a => String(a)).join(' '));
    originalLog.apply(console, args);
  };
  const originalError = console.error;
  console.error = (...args) => {
    window.allConsoleLogs.push('ERROR: ' + args.map(a => String(a)).join(' '));
    originalError.apply(console, args);
  };
  window.addEventListener('error', (e) => {
    console.log('WINDOW ERROR:', e.message);
    window.moduleErrors.push(e.message);
  });
  window.addEventListener('unhandledrejection', (e) => {
    console.log('UNHANDLED REJECTION:', e.reason);
    window.moduleErrors.push(String(e.reason));
  });
  console.log('main.js init() called');
  console.log('document.body:', document.body);
  console.log('document.body.innerHTML length before:', document.body.innerHTML.length);
  document.body.innerHTML = `
    <div class="app" id="app">
      <header class="header" id="header" role="banner">
        <div class="header-title" id="headerTitle">Frequency</div>
        <div class="header-actions" id="headerActions"></div>
      </header>
      <main id="main" role="main"></main>
      <nav class="tab-bar" id="tabBar" role="navigation" aria-label="Main navigation">
        <button class="tab-btn" data-screen="swipe" aria-label="Swipe">
          <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"></path></svg>
          <span>Swipe</span>
        </button>
        <button class="tab-btn" data-screen="matches" aria-label="Matches">
          <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"></path></svg>
          <span>Matches</span>
        </button>
        <button class="tab-btn" data-screen="profile" aria-label="Profile">
          <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path><circle cx="12" cy="7" r="4"></circle></svg>
          <span>Profile</span>
        </button>
      </nav>
      <div class="toast" id="toast" role="alert" aria-live="polite"></div>
      <div class="modal-overlay" id="modalOverlay" role="dialog" aria-modal="true" aria-labelledby="modalTitle">
        <div class="modal" id="modal">
          <div class="modal-header">
            <h3 class="modal-title" id="modalTitle"></h3>
            <button class="modal-close" id="modalClose" aria-label="Close">
              <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>
            </button>
          </div>
          <div class="modal-body" id="modalBody"></div>
          <div class="modal-footer" id="modalFooter"></div>
        </div>
      </div>
    </div>
  `;
  console.log('document.body.innerHTML length after:', document.body.innerHTML.length);

  const app = document.getElementById('app');
  console.log('app element:', app);
  const main = document.getElementById('main');
  console.log('main element:', main);
  const header = document.getElementById('header');
  const headerTitle = document.getElementById('headerTitle');
  const headerActions = document.getElementById('headerActions');
  const tabBar = document.getElementById('tabBar');
  const toastEl = document.getElementById('toast');
  const modalOverlay = document.getElementById('modalOverlay');
  const modalTitle = document.getElementById('modalTitle');
  const modalBody = document.getElementById('modalBody');
  const modalFooter = document.getElementById('modalFooter');
  const modalClose = document.getElementById('modalClose');

  window.showToast = (message, type = 'success') => showToast(toastEl, message, type);
  window.showModal = (title, body, footer = '') => {
    modalTitle.textContent = title;
    modalBody.innerHTML = body;
    modalFooter.innerHTML = footer;
    modalOverlay.classList.add('show');
    document.body.style.overflow = 'hidden';
  };
  window.hideModal = () => {
    modalOverlay.classList.remove('show');
    document.body.style.overflow = '';
  };

  modalClose.addEventListener('click', hideModal);
  modalOverlay.addEventListener('click', (e) => { if (e.target === modalOverlay) hideModal(); });
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape') hideModal(); });

  store.onAuthChange(async (user) => {
    updateHeader(user);
    updateTabBar(user);
    await router.navigate(router.currentRoute || (user ? 'swipe' : 'welcome'));
  });

  function updateHeader(user) {
    if (user) {
      header.style.display = 'flex';
      headerTitle.textContent = 'Frequency';
      headerActions.innerHTML = `
        <button class="icon-btn" id="btnSettings" aria-label="Settings">
          <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"></circle><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"></path></svg>
        </button>
      `;
      document.getElementById('btnSettings')?.addEventListener('click', () => router.navigate('settings'));
    } else {
      header.style.display = 'none';
    }
  }

  function updateTabBar(user) {
    if (user) {
      tabBar.style.display = 'flex';
      document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', () => router.navigate(btn.dataset.screen));
      });
    } else {
      tabBar.style.display = 'none';
    }
  }

  async function renderCurrentScreen() {
    const screen = router.currentScreen;
    const user = store.user;
    main.innerHTML = await renderScreen(screen, user);
    setActiveTab(screen);
  }

  function setActiveTab(screen) {
    document.querySelectorAll('.tab-btn').forEach(btn => {
      btn.classList.toggle('active', btn.dataset.screen === screen);
      btn.setAttribute('aria-selected', btn.dataset.screen === screen);
    });
  }

  router.onNavigate = renderCurrentScreen;
  eval("console.log('router.onNavigate set, calling router.init()')");

  await router.init();
  eval("console.log('router.init() completed')");
  registerSW();
}

// ES modules are deferred; DOM is ready by the time this runs
// Expose init for inline script fallback and ensure it runs
const _boot = (() => {
  window.__frequencyInit = init;
  // Auto-run if DOM is ready
  if (document.readyState !== 'loading') {
    init().catch(err => console.error('init failed:', err));
  }
})();
export { _boot };