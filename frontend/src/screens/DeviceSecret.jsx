import { h } from 'preact'
import { useState, useEffect } from 'preact/hooks'
import { setScreen, markScreenReady } from '../app.jsx'
import { api } from '../api.js'
import { Logo } from '../components/Logo.jsx'

export default function DeviceSecret() {
  const [deviceSecret, setDeviceSecret] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [copied, setCopied] = useState(false)
  const [secretSaved, setSecretSaved] = useState(false)

  useEffect(() => {
    markScreenReady()
  }, [])

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(deviceSecret)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch (e) {
      console.error('Copy failed:', e)
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    if (!deviceSecret.trim()) {
      setError('Please enter your key')
      return
    }

    if (!secretSaved) {
      setError('Please confirm you have saved your key')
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
      <div class="welcome-content entrance-stagger" style={{ flex: 1, padding: 'var(--space-8) var(--space-4)' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 'var(--space-3)', marginBottom: 'var(--space-6)' }}>
          <Logo size={64} />
          <span style={{ fontSize: 'var(--text-3xl)', fontWeight: 600, letterSpacing: '-0.02em' }}>frequency</span>
        </div>
        <h1 class="auth-title">Sign In with Your Key</h1>
        <p class="auth-subtitle">Enter your key to access your account.</p>
        <div class="auth-form">
          {error && (
            <p class="input-error" style={{
              textAlign: 'center',
              marginBottom: 'var(--space-4)',
              padding: 'var(--space-3)',
              background: 'var(--color-error-bg)',
              border: '1px solid var(--color-error)',
              borderRadius: 'var(--radius-md)'
            }}>
              {error}
            </p>
          )}
          <div class="input-group">
            <label class="input-label" for="deviceSecret">Your key</label>
            <div class="secret-card" style={{
              background: 'var(--color-bg-muted)',
              border: '1px solid var(--color-border)',
              borderRadius: 'var(--radius-lg)',
              padding: 'var(--space-3)',
              display: 'flex',
              alignItems: 'center',
              gap: 'var(--space-3)',
            }}>
              <input
                type="text"
                id="deviceSecret"
                name="device_secret"
                class="input-field"
                placeholder="Paste your key here"
                style={{
                  flex: 1,
                  fontFamily: 'var(--font-mono)',
                  fontSize: 'var(--text-sm)',
                  letterSpacing: '0.5px',
                  background: 'transparent',
                  border: 'none',
                  outline: 'none',
                  color: 'var(--color-text)',
                  minHeight: '40px',
                }}
                value={deviceSecret}
                onChange={e => setDeviceSecret(e.target.value)}
                autoComplete="off"
              />
              <button
                type="button"
                class="btn btn-secondary btn-sm"
                style={{
                  height: '40px',
                  padding: '0 var(--space-3)',
                  whiteSpace: 'nowrap',
                  flexShrink: 0
                }}
                onClick={handleCopy}
                aria-label={copied ? 'Copied to clipboard' : 'Copy to clipboard'}
                disabled={!deviceSecret}
              >
                {copied ? '✓ Copied' : 'Copy'}
              </button>
            </div>
            <p class="input-hint">Your 32-byte key (looks like: abc123...xyz)</p>
          </div>
          <div class="input-group checkbox-row" style={{ marginTop: 'var(--space-4)' }}>
            <input
              type="checkbox"
              id="secretSaved"
              name="secret_saved"
              defaultChecked={false}
              onChange={(e) => setSecretSaved(e.target.checked)}
            />
            <label htmlFor="secretSaved">I have saved this key in a secure place (password manager, notes, etc.)</label>
          </div>
          <div style={{
            padding: 'var(--space-4)',
            background: 'var(--color-accent-soft)',
            border: '1px solid var(--color-accent)',
            borderRadius: 'var(--radius-md)',
            marginBottom: 'var(--space-4)',
            fontSize: 'var(--text-sm)',
            color: 'var(--color-accent)',
            lineHeight: 'var(--leading-relaxed)'
          }}>
            This key is the only way to access your account on this device. Keep it safe — anyone with it can sign in as you. <strong>You will not be able to recover it if lost.</strong>
          </div>
          <button
            type="button"
            class="btn btn-primary btn-block btn-lg"
            onClick={handleSubmit}
            disabled={submitting || !deviceSecret.trim() || !secretSaved}
            style={{ marginTop: 'var(--space-2)' }}
          >
            {submitting ? 'Signing in...' : 'Sign In'}
          </button>
        </div>
        <p class="auth-footer"><a href="#" onClick={(e) => { e.preventDefault(); setScreen('welcome'); }}>Back to welcome</a></p>
      </div>
    </div>
  )
}