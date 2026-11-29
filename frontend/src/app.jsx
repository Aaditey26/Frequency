import { h } from 'preact'
import { Router } from 'preact-router'
import { useSignal } from '@preact/signals'
import { useState, useEffect, useCallback } from 'preact/hooks'

// Styles are in public/styles.css

export const currentScreen = useSignal('welcome')
export const user = useSignal(null)
export const screenReady = useSignal(false)

export function setScreen(name) {
  currentScreen.value = name
  screenReady.value = false
  // Navigate via hash for preact-router
  if (typeof window !== 'undefined') {
    window.location.hash = '#' + name
  }
}

export function setUser(u) {
  user.value = u
}

export function markScreenReady() {
  screenReady.value = true
}

export async function initApp() {
  // Check for existing auth on load
  const token = localStorage.getItem('access_token')
  if (token) {
    try {
      const res = await fetch('/auth/me', {
        headers: { Authorization: `Bearer ${token}` }
      })
      if (res.ok) {
        const data = await res.json()
        setUser({ id: data.id, first_name: data.display_name })
        setScreen('swipe')
      } else {
        localStorage.removeItem('access_token')
        localStorage.removeItem('refresh_token')
        setScreen('welcome')
      }
    } catch {
      setScreen('welcome')
    }
  } else {
    setScreen('welcome')
  }
}

// Screen components (lazy loaded)
const Welcome = useState(() => import('./screens/Welcome').then(m => m.default))
const QuickStart = useState(() => import('./screens/QuickStart').then(m => m.default))
const DeviceSecret = useState(() => import('./screens/DeviceSecret').then(m => m.default))
const QuickStartResult = useState(() => import('./screens/QuickStartResult').then(m => m.default))
const Onboarding = useState(() => import('./screens/Onboarding').then(m => m.default))
const Swipe = useState(() => import('./screens/Swipe').then(m => m.default))
const Matches = useState(() => import('./screens/Matches').then(m => m.default))
const MatchDetail = useState(() => import('./screens/MatchDetail').then(m => m.default))
const Profile = useState(() => import('./screens/Profile').then(m => m.default))
const Settings = useState(() => import('./screens/Settings').then(m => m.default))

const Suspense = ({ children, fallback }) => {
  const [Component] = children
  if (!Component) return fallback
  return <Component />
}

export default function App() {
  const [showTabBar, setShowTabBar] = useState(false)

  useEffect(() => {
    setShowTabBar(!!user.value)
  }, [user.value])

  return (
    <div class="app" id="app">
      <header class="header" id="header" role="banner" style={{ display: user.value ? 'flex' : 'none' }}>
        <div class="header-title" id="headerTitle">Frequency</div>
        <div class="header-actions" id="headerActions">
          <button class="icon-btn" id="btnSettings" aria-label="Settings" onClick={() => setScreen('settings')}>
            <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round">
              <circle cx="12" cy="12" r="3"></circle>
              <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"></path>
            </svg>
          </button>
        </div>
      </header>

      <main id="main" role="main">
        <Router>
          <Welcome path="welcome" />
          <QuickStart path="quickStart" />
          <DeviceSecret path="deviceSecret" />
          <QuickStartResult path="quickStartResult" />
          <Onboarding path="onboarding" />
          <Swipe path="swipe" />
          <Matches path="matches" />
          <MatchDetail path="matchDetail/:matchId" />
          <Profile path="profile" />
          <Settings path="settings" />
        </Router>
      </main>

      <nav class="tab-bar" id="tabBar" role="navigation" aria-label="Main navigation" style={{ display: showTabBar ? 'flex' : 'none' }}>
        <button class="tab-btn" data-screen="swipe" aria-label="Swipe" onClick={() => setScreen('swipe')}>
          <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"></path></svg>
          <span>Swipe</span>
        </button>
        <button class="tab-btn" data-screen="matches" aria-label="Matches" onClick={() => setScreen('matches')}>
          <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"></path></svg>
          <span>Matches</span>
        </button>
        <button class="tab-btn" data-screen="profile" aria-label="Profile" onClick={() => setScreen('profile')}>
          <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path><circle cx="12" cy="7" r="4"></circle></svg>
          <span>Profile</span>
        </button>
      </nav>

      <div class="toast" id="toast" role="alert" aria-live="polite"></div>
      <div class="modal-overlay" id="modalOverlay" role="dialog" aria-modal="true" aria-labelledby="modalTitle">
        <div class="modal" id="modal">
          <div class="modal-header">
            <h3 class="modal-title" id="modalTitle"></h3>
            <button class="modal-close" id="modalClose" aria-label="Close">
              <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>
            </button>
          </div>
          <div class="modal-body" id="modalBody"></div>
          <div class="modal-footer" id="modalFooter"></div>
        </div>
      </div>
    </div>
  )
}