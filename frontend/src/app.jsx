import { h } from 'preact'
import { Router, route } from 'preact-router'
import { signal } from '@preact/signals'
import { useState, useEffect, useCallback, useRef } from 'preact/hooks'
import { LightTrail } from './components/LightTrail.jsx'

// Styles are in public/styles.css

export const currentScreen = signal('welcome')
export const user = signal(null)
export const screenReady = signal(false)

export function setScreen(name) {
  currentScreen.value = name
  screenReady.value = false
  // Use preact-router's route function for proper navigation
  if (typeof window !== 'undefined') {
    route('/' + name, true) // true = replace state (no history entry)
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

// Portal component - renders children directly under document.body
function Portal({ children }) {
  const elRef = useRef(null)

  useEffect(() => {
    if (!elRef.current) {
      elRef.current = document.createElement('div')
      document.body.appendChild(elRef.current)
    }
    return () => {
      if (elRef.current && elRef.current.parentNode === document.body) {
        document.body.removeChild(elRef.current)
      }
    }
  }, [])

  if (!elRef.current) return null
  return h('div', { ref: elRef }, children)
}

// Screen components (eagerly loaded for stability)
import Welcome from './screens/Welcome.jsx'
import QuickStart from './screens/QuickStart.jsx'
import DeviceSecret from './screens/DeviceSecret.jsx'
import QuickStartResult from './screens/QuickStartResult.jsx'
import Onboarding from './screens/Onboarding.jsx'
import Swipe from './screens/Swipe.jsx'
import Matches from './screens/Matches.jsx'
import MatchDetail from './screens/MatchDetail.jsx'
import Profile from './screens/Profile.jsx'
import Settings from './screens/Settings.jsx'

export default function App() {
  const [showTabBar, setShowTabBar] = useState(false)
  const [showLightTrail, setShowLightTrail] = useState(false)

  useEffect(() => {
    setShowTabBar(!!user.value)
    // Show LightTrail only when NOT authenticated (welcome, quickstart, device secret, onboarding)
    setShowLightTrail(!user.value)
  }, [user.value])

  return (
    <div class="app" id="app">
      {showLightTrail && <Portal><LightTrail /></Portal>}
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
          <Welcome path="/" default />
          <Welcome path="/welcome" />
          <QuickStart path="/quickStart" />
          <DeviceSecret path="/deviceSecret" />
          <QuickStartResult path="/quickStartResult" />
          <Onboarding path="/onboarding" />
          <Swipe path="/swipe" />
          <Matches path="/matches" />
          <MatchDetail path="/matchDetail/:matchId" />
          <Profile path="/profile" />
          <Settings path="/settings" />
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