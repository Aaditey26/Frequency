export function registerSW() {
  if ('serviceWorker' in navigator) {
    window.addEventListener('load', async () => {
      try {
        const registration = await navigator.serviceWorker.register('/sw.js');
        console.log('Service Worker registered:', registration.scope);

        registration.addEventListener('updatefound', () => {
          const newWorker = registration.installing;
          newWorker.addEventListener('statechange', () => {
            if (newWorker.state === 'installed' && navigator.serviceWorker.controller) {
              if (confirm('A new version of Frequency is available. Reload to update?')) {
                window.location.reload();
              }
            }
          });
        });
      } catch (err) {
        console.log('Service Worker registration failed:', err);
      }
    });

    // Store deferred prompt for Settings screen to use
    window.addEventListener('beforeinstallprompt', (e) => {
      e.preventDefault();
      window.__deferredInstallPrompt = e;
    });

    window.addEventListener('appinstalled', () => {
      console.log('PWA installed');
      window.__deferredInstallPrompt = null;
      // Notify Settings screen if open
      window.dispatchEvent(new CustomEvent('appinstalled'));
    });
  }
}

// Helper for Settings screen
export function getDeferredInstallPrompt() {
  return window.__deferredInstallPrompt;
}

export function promptInstall() {
  const deferredPrompt = window.__deferredInstallPrompt;
  if (deferredPrompt) {
    deferredPrompt.prompt();
    deferredPrompt.userChoice.then(({ outcome }) => {
      if (outcome === 'accepted') {
        console.log('User accepted install');
      }
      window.__deferredInstallPrompt = null;
      window.dispatchEvent(new CustomEvent('appinstalled'));
    });
  }
}