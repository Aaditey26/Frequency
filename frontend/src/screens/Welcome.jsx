import { h } from 'preact'
import { useEffect } from 'preact/hooks'
import { setScreen, markScreenReady } from '../app.jsx'

export default function Welcome() {
  useEffect(() => {
    markScreenReady()
  }, [])

  return (
    <div class="screen active auth-screen" id="welcomeScreen">
      <svg class="auth-logo" viewBox="0 0 128 128" fill="none" xmlns="http://www.w3.org/2000/svg">
        <rect width="128" height="128" rx="28" fill="#1a1a2e"/>
        <path d="M32 64 Q32 40 56 40 Q80 40 80 64 Q80 88 56 88 Q32 88 32 64 Z" fill="none" stroke="#e8e8e8" strokeWidth="6" strokeLinecap="round" strokeLinejoin="round"/>
        <path d="M72 64 Q72 48 88 48 Q104 48 104 64 Q104 80 88 80 Q72 80 72 64 Z" fill="none" stroke="#e8e8e8" strokeWidth="6" strokeLinecap="round" strokeLinejoin="round"/>
        <path d="M56 40 Q56 24 72 24 Q88 24 88 40" fill="none" stroke="#e8e8e8" strokeWidth="6" strokeLinecap="round" strokeLinejoin="round"/>
        <path d="M72 88 Q72 104 88 104 Q104 104 104 88" fill="none" stroke="#e8e8e8" strokeWidth="6" strokeLinecap="round" strokeLinejoin="round"/>
        <circle cx="44" cy="52" r="3" fill="#e8e8e8"/>
        <circle cx="44" cy="76" r="3" fill="#e8e8e8"/>
        <circle cx="96" cy="52" r="3" fill="#e8e8e8"/>
        <circle cx="96" cy="76" r="3" fill="#e8e8e8"/>
      </svg>
      <h1 class="auth-title">Welcome to Frequency</h1>
      <p class="auth-subtitle">Find people who get you. Match on taste, connect on depth.</p>
      <div class="auth-form">
        <button type="button" class="btn btn-primary btn-block" id="btnQuickStart" onClick={() => setScreen('quickStart')}>Quick Start</button>
        <div class="auth-divider">or</div>
        <button type="button" class="btn btn-secondary btn-block" id="btnDeviceSecret" onClick={() => setScreen('deviceSecret')}>Sign in with Device Secret</button>
      </div>
      <p class="auth-footer">By continuing, you agree to our <a href="#">Terms</a> and <a href="#">Privacy Policy</a>.</p>
    </div>
  )
}