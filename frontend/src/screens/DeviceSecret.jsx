import { h } from 'preact'
import { useState, useEffect } from 'preact/hooks'
import { setScreen, markScreenReady } from '../app.jsx'
import { api } from '../api.js'

export default function DeviceSecret() {
  const [deviceSecret, setDeviceSecret] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    markScreenReady()
  }, [])

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    if (!deviceSecret.trim()) {
      setError('Please enter your device secret')
      return
    }

    setSubmitting(true)
    try {
      const result = await api.auth.deviceSecret({ device_secret: deviceSecret.trim() })
      localStorage.setItem('access_token', result.access_token)
      localStorage.setItem('refresh_token', result.refresh_token || '')
      setScreen('onboarding')
    } catch (err) {
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div class="screen active auth-screen" id="deviceSecretScreen">
      <svg class="auth-logo" viewBox="0 0 128 128" fill="none" xmlns="http://www.w3.org/2000/svg">
        <rect width="128" height="128" rx="28" fill="var(--color-accent)"/>
        <path d="M32 64 Q32 40 56 40 Q80 40 80 64 Q80 88 56 88 Q32 88 32 64 Z" fill="none" stroke="white" strokeWidth="6" strokeLinecap="round" strokeLinejoin="round" opacity="0.9"/>
        <path d="M72 64 Q72 48 88 48 Q104 48 104 64 Q104 80 88 80 Q72 80 72 64 Z" fill="none" stroke="white" strokeWidth="6" strokeLinecap="round" strokeLinejoin="round" opacity="0.9"/>
        <path d="M56 40 Q56 24 72 24 Q88 24 88 40" fill="none" stroke="white" strokeWidth="6" strokeLinecap="round" strokeLinejoin="round" opacity="0.9"/>
        <path d="M72 88 Q72 104 88 104 Q104 104 104 88" fill="none" stroke="white" strokeWidth="6" strokeLinecap="round" strokeLinejoin="round" opacity="0.9"/>
        <circle cx="44" cy="52" r="3" fill="white" opacity="0.9"/>
        <circle cx="44" cy="76" r="3" fill="white" opacity="0.9"/>
        <circle cx="96" cy="52" r="3" fill="white" opacity="0.9"/>
        <circle cx="96" cy="76" r="3" fill="white" opacity="0.9"/>
      </svg>
      <h1 class="auth-title">Sign In with Device Secret</h1>
      <p class="auth-subtitle">Enter your device secret to access your account.</p>
      <div class="auth-form">
        <form id="deviceSecretForm" novalidate onSubmit={handleSubmit}>
          {error && <p class="input-error">{error}</p>}
          <div class="input-group">
            <label class="input-label" for="deviceSecret">Device Secret</label>
            <input type="password" id="deviceSecret" name="device_secret" class="input-field" placeholder="Paste your device secret here" required autoComplete="off" value={deviceSecret} onChange={(e) => setDeviceSecret(e.target.value)} />
            <p class="input-hint">Your 32-byte device secret (looks like: abc123...xyz)</p>
          </div>
          <button type="submit" class="btn btn-primary btn-block" disabled={submitting}>{submitting ? 'Signing in...' : 'Sign In'}</button>
        </form>
      </div>
      <p class="auth-footer"><a href="#" onClick={(e) => { e.preventDefault(); setScreen('welcome'); }}>Back to welcome</a></p>
    </div>
  )
}