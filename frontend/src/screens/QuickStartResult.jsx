import { h } from 'preact'
import { useEffect, useState } from 'preact/hooks'
import { setScreen, markScreenReady } from '../app.jsx'

export default function QuickStartResult() {
  const [deviceSecret, setDeviceSecret] = useState('')
  const [recoveryCode, setRecoveryCode] = useState('')
  const [displayName, setDisplayName] = useState('')

  useEffect(() => {
    const ds = localStorage.getItem('device_secret') || ''
    const rc = localStorage.getItem('recovery_code') || ''
    const dn = localStorage.getItem('user_display_name') || ''
    setDeviceSecret(ds)
    setRecoveryCode(rc)
    setDisplayName(dn)
    markScreenReady()
  }, [])

  const copyToClipboard = async (text, label) => {
    try {
      await navigator.clipboard.writeText(text)
      window.showToast(`${label} copied!`)
    } catch {
      window.showToast('Failed to copy', 'error')
    }
  }

  return (
    <div class="screen active auth-screen" id="quickStartResultScreen">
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
      <h1 class="auth-title">Account Created!</h1>
      <p class="auth-subtitle">Welcome, {displayName}! Save these credentials securely.</p>
      <div class="auth-form">
        <div class="credential-box">
          <h3>Device Secret (save this!)</h3>
          <code id="deviceSecretDisplay">{deviceSecret}</code>
          <button type="button" class="btn btn-secondary btn-sm" onClick={() => copyToClipboard(deviceSecret, 'Device secret')}>Copy</button>
        </div>
        <div class="credential-box">
          <h3>Recovery Code (save this too!)</h3>
          <code id="recoveryCodeDisplay">{recoveryCode || 'Not generated'}</code>
          <button type="button" class="btn btn-secondary btn-sm" onClick={() => copyToClipboard(recoveryCode, 'Recovery code')}>Copy</button>
        </div>
        <p class="input-hint"><strong>Important:</strong> These are shown only once. Save them in a password manager or secure location. You'll need the device secret to sign in on this or any device.</p>
        <button type="button" class="btn btn-primary btn-block" id="btnContinueOnboarding" onClick={() => setScreen('onboarding')}>Continue to Onboarding</button>
      </div>
    </div>
  )
}