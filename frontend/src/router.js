const routes = {
  welcome: { auth: false },
  quickStart: { auth: false },
  deviceSecret: { auth: false },
  quickStartResult: { auth: false },
  onboarding: { auth: true },
  swipe: { auth: true },
  matches: { auth: true },
  matchDetail: { auth: true, param: 'matchId' },
  profile: { auth: true },
  settings: { auth: true },
};

let currentRoute = null;
let currentScreen = null;
let routeParams = {};
let onNavigateCallback = null;

function parseHash() {
  const hash = window.location.hash.slice(1) || 'welcome';
  const [path, queryString] = hash.split('?');
  const params = {};
  if (queryString) {
    new URLSearchParams(queryString).forEach((v, k) => params[k] = v);
  }
  return { path, params };
}

function matchRoute(path) {
  for (const [name, config] of Object.entries(routes)) {
    if (config.param) {
      const pattern = name.replace(config.param, '([^/]+)');
      const regex = new RegExp(`^${pattern}$`);
      const match = path.match(regex);
      if (match) return { name, config, paramValue: match[1] };
    } else if (path === name) {
      return { name, config, paramValue: null };
    }
  }
  return { name: 'welcome', config: routes.welcome, paramValue: null };
}

async function navigate(to, params = {}) {
  const { name, config, paramValue } = matchRoute(to);
  const requireAuth = config.auth;

  if (requireAuth && !localStorage.getItem('access_token')) {
    window.location.hash = '#welcome';
    return;
  }

  currentRoute = to;
  currentScreen = name;
  routeParams = { ...params };
  if (paramValue) routeParams[Object.keys(routes[name] || {})[0] || 'id'] = paramValue;

  window.location.hash = `#${to}${Object.keys(params).length ? '?' + new URLSearchParams(params).toString() : ''}`;

  if (onNavigateCallback) await onNavigateCallback();
}

function init() {
  console.log('router.init() called');
  window.addEventListener('hashchange', async () => {
    console.log('hashchange event fired');
    const { path, params } = parseHash();
    const { name, config, paramValue } = matchRoute(path);
    const requireAuth = config.auth;

    if (requireAuth && !localStorage.getItem('access_token')) {
      window.location.hash = '#welcome';
      return;
    }

    currentRoute = path;
    currentScreen = name;
    routeParams = { ...params };
    if (paramValue) routeParams[Object.keys(routes[name] || {})[0] || 'id'] = paramValue;

    if (onNavigateCallback) await onNavigateCallback();
  });

  const { path, params } = parseHash();
  console.log('Initial parseHash:', { path, params });
  const { name, config, paramValue } = matchRoute(path);
  currentRoute = path;
  currentScreen = name;
  routeParams = { ...params };
  if (paramValue) routeParams[Object.keys(routes[name] || {})[0] || 'id'] = paramValue;

  // Trigger initial render if callback is already set
  console.log('onNavigateCallback:', onNavigateCallback ? 'set' : 'NOT SET');
  if (onNavigateCallback) {
    console.log('Calling onNavigateCallback');
    onNavigateCallback();
  } else {
    console.log('onNavigateCallback not set, initial render skipped');
  }
}

export const router = {
  get currentRoute() { return currentRoute; },
  get currentScreen() { return currentScreen; },
  get params() { return routeParams; },
  navigate,
  init,
  set onNavigate(cb) { onNavigateCallback = cb; },
  get onNavigate() { return onNavigateCallback; },
};