import { render } from 'preact'
import { registerSW } from './sw-register.js'
import App, { initApp } from './app.jsx'
import { screenReady } from './app.jsx'

// Global toast function
window.showToast = (message, type = 'success') => {
  const toastEl = document.getElementById('toast')
  if (!toastEl) return
  toastEl.textContent = message
  toastEl.className = `toast show ${type}`
  setTimeout(() => toastEl.classList.remove('show'), 3000)
}

// Global modal functions
window.showModal = (title, body, footer = '') => {
  const modalTitle = document.getElementById('modalTitle')
  const modalBody = document.getElementById('modalBody')
  const modalFooter = document.getElementById('modalFooter')
  const modalOverlay = document.getElementById('modalOverlay')
  if (modalTitle) modalTitle.textContent = title
  if (modalBody) modalBody.innerHTML = body
  if (modalFooter) modalFooter.innerHTML = footer
  if (modalOverlay) {
    modalOverlay.classList.add('show')
    document.body.style.overflow = 'hidden'
  }
}
window.hideModal = () => {
  const modalOverlay = document.getElementById('modalOverlay')
  if (modalOverlay) {
    modalOverlay.classList.remove('show')
    document.body.style.overflow = ''
  }
}

document.addEventListener('DOMContentLoaded', async () => {
  render(<App />, document.getElementById('app') || document.body)

  // Initialize auth state
  await initApp()

  // Expose screenReady for tests
  window.__screenReady = () => screenReady.value

  registerSW()
})