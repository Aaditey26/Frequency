import { h } from 'preact'
import { useEffect, useState } from 'preact/hooks'
import { setScreen, markScreenReady } from '../app.jsx'
import { Logo } from '../components/Logo.jsx'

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
      <div class="welcome-content entrance-stagger" style={{ flex: 1, padding: 'var(--space-8) var(--space-4)' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 'var(--space-3)', marginBottom: 'var(--space-6)' }}>
          <Logo size={64} />
          <span style={{ fontSize: 'var(--text-3xl)', fontWeight: 600, letterSpacing: '-0.02em' }}>frequency</span>
        </div>
        <div style={{
          width: '80px',
          height: '80px',
          margin: '0 auto var(--space-6)',
          background: 'var(--color-success)',
          borderRadius: 'var(--radius-xl)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
        }}>
          <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="white" strokeWidth={3} strokeLinecap="round" strokeLinejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg>
        </div>
        <h1 class="auth-title">Account Created!</h1>
        <p class="auth-subtitle">Welcome, {displayName}! Save these credentials securely.</p>
        <div class="auth-form">
          <div class="quick-result-card">
            <div class="quick-result-label">Device Secret (save this!)</div>
            <div style={{ display: 'flex', gap: 'var(--space-2)', alignItems: 'center' }}>
              <div class="quick-result-value" id="deviceSecretDisplay" style={{ flex: 1 }}>{deviceSecret}</div>
              <button type="button" class="btn btn-secondary" onClick={() => copyToClipboard(deviceSecret, 'Device secret')}>Copy</button>
            </div>
          </div>
          <div class="quick-result-card">
            <div class="quick-result-label">Recovery Code (save this too!)</div>
            <div style={{ display: 'flex', gap: 'var(--space-2)', alignItems: 'center' }}>
              <div class="quick-result-value" id="recoveryCodeDisplay" style={{ flex: 1 }}>{recoveryCode || 'Not generated'}</div>
              <button type="button" class="btn btn-secondary" onClick={() => copyToClipboard(recoveryCode, 'Recovery code')}>Copy</button>
            </div>
          </div>
          <p class="input-hint" style={{ marginTop: 'var(--space-4)' }}><strong>Important:</strong> These are shown only once. Save them in a password manager or secure location. You'll need the device secret to sign in on this or any device.</p>
          <button type="button" class="btn btn-primary btn-block btn-lg" id="btnContinueOnboarding" onClick={() => setScreen('onboarding')}>Continue to Onboarding</button>
        </div>
      </div>
    </div>
  )
}