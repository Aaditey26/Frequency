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

    let deferredPrompt;
    window.addEventListener('beforeinstallprompt', (e) => {
      e.preventDefault();
      deferredPrompt = e;
      showInstallButton();
    });

    window.addEventListener('appinstalled', () => {
      console.log('PWA installed');
      hideInstallButton();
      deferredPrompt = null;
    });

    function showInstallButton() {
      if (document.getElementById('installPrompt')) return;
      const btn = document.createElement('button');
      btn.id = 'installPrompt';
      btn.className = 'btn btn-primary';
      btn.style.position = 'fixed';
      btn.style.bottom = 'calc(var(--tab-bar-height) + var(--safe-bottom) + 16px)';
      btn.style.left = '50%';
      btn.style.transform = 'translateX(-50%)';
      btn.style.zIndex = '500';
      btn.textContent = 'Install Frequency';
      btn.addEventListener('click', async () => {
        if (deferredPrompt) {
          deferredPrompt.prompt();
          const { outcome } = await deferredPrompt.userChoice;
          if (outcome === 'accepted') {
            console.log('User accepted install');
          }
          deferredPrompt = null;
          hideInstallButton();
        }
      });
      document.body.appendChild(btn);
    }

    function hideInstallButton() {
      const btn = document.getElementById('installPrompt');
      if (btn) btn.remove();
    }
  }
}