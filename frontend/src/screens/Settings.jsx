import { h } from 'preact'
import { useState, useEffect } from 'preact/hooks'
import { setScreen, markScreenReady, user } from '../app.jsx'
import { api } from '../api.js'

export default function Settings() {
  const [preferences, setPreferences] = useState({
    min_age: 18,
    max_age: 99,
    genders_of_interest: ['everyone'],
    cities_of_interest: [],
  })
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [deviceSecret, setDeviceSecret] = useState('')
  const [showDeviceSecret, setShowDeviceSecret] = useState(false)
  const [recoveryCode, setRecoveryCode] = useState('')
  const [showRecoveryCode, setShowRecoveryCode] = useState(false)

  const GENDER_OPTIONS = [
    { value: 'everyone', label: 'Everyone' },
    { value: 'woman', label: 'Women' },
    { value: 'man', label: 'Men' },
    { value: 'nonbinary', label: 'Non-binary' },
    { value: 'other', label: 'Other' },
    { value: 'prefer_not', label: 'Prefer not to say' },
  ]

  useEffect(() => {
    markScreenReady()
    loadPreferences()
    loadCredentials()
  }, [])

  const loadPreferences = async () => {
    try {
      const prefs = await api.preferences.get()
      if (prefs) {
        setPreferences({
          min_age: prefs.min_age || 18,
          max_age: prefs.max_age || 99,
          genders_of_interest: prefs.genders_of_interest || ['everyone'],
          cities_of_interest: prefs.cities_of_interest || [],
        })
      }
    } catch (e) {
      console.log('No preferences yet')
    } finally {
      setLoading(false)
    }
  }

  const loadCredentials = () => {
    setDeviceSecret(localStorage.getItem('device_secret') || '')
    setRecoveryCode(localStorage.getItem('recovery_code') || '')
  }

  const handleSavePreferences = async () => {
    setSaving(true)
    try {
      await api.preferences.update(preferences)
      window.showToast('Preferences saved')
    } catch (err) {
      window.showToast(err.message, 'error')
    } finally {
      setSaving(false)
    }
  }

  const copyToClipboard = async (text, label) => {
    try {
      await navigator.clipboard.writeText(text)
      window.showToast(`${label} copied!`)
    } catch {
      window.showToast('Failed to copy', 'error')
    }
  }

  const handleLogout = () => {
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
    localStorage.removeItem('device_secret')
    localStorage.removeItem('recovery_code')
    setScreen('welcome')
  }

  if (loading) {
    return (
      <div class="screen active" id="settingsScreen">
        <div class="page">
          <div class="loading" style={{ display: 'flex' }}>
            <div class="loading-spinner"></div>
            <p>Loading...</p>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div class="screen active" id="settingsScreen">
      <div class="page">
        <h1 style={{ marginBottom: 'var(--space-6)' }}>Settings</h1>

        <div style={{ background: 'var(--color-bg-elevated)', borderRadius: 'var(--radius-xl)', padding: 'var(--space-6)', marginBottom: 'var(--space-6)', border: '1px solid var(--color-border)' }}>
          <h2 style={{ marginBottom: 'var(--space-4)' }}>Discovery Preferences</h2>

          <div style={{ marginBottom: 'var(--space-4)' }}>
            <label class="input-label" style={{ display: 'block', marginBottom: 'var(--space-2)' }}>Age Range</label>
            <div style={{ display: 'flex', gap: 'var(--space-3)', alignItems: 'flex-end' }}>
              <div class="input-group" style={{ flex: 1 }}>
                <input type="number" min="18" max="99" value={preferences.min_age} onChange={e => setPreferences(prev => ({ ...prev, min_age: Math.min(parseInt(e.target.value) || 18, preferences.max_age) }))} placeholder="Min" />
              </div>
              <span style={{ color: 'var(--color-text-muted)' }}>to</span>
              <div class="input-group" style={{ flex: 1 }}>
                <input type="number" min="18" max="99" value={preferences.max_age} onChange={e => setPreferences(prev => ({ ...prev, max_age: Math.max(parseInt(e.target.value) || 99, preferences.min_age) }))} placeholder="Max" />
              </div>
            </div>
          </div>

          <div style={{ marginBottom: 'var(--space-4)' }}>
            <label class="input-label" style={{ display: 'block', marginBottom: 'var(--space-2)' }}>Genders of Interest</label>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 'var(--space-2)' }}>
              {GENDER_OPTIONS.map(opt => (
                <label key={opt.value} style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-1)', cursor: 'pointer' }}>
                  <input type="checkbox" value={opt.value} checked={preferences.genders_of_interest.includes(opt.value)} onChange={e => setPreferences(prev => {
                    const arr = [...prev.genders_of_interest]
                    if (e.target.checked) {
                      if (opt.value === 'everyone') return { ...prev, genders_of_interest: ['everyone'] }
                      arr.push(opt.value)
                      return { ...prev, genders_of_interest: arr.filter(g => g !== 'everyone') }
                    } else {
                      return { ...prev, genders_of_interest: arr.filter(g => g !== opt.value) || ['everyone'] }
                    }
                  })} />
                  <span style={{ fontSize: 'var(--text-sm)' }}>{opt.label}</span>
                </label>
              ))}
            </div>
          </div>

          <div>
            <label class="input-label" style={{ display: 'block', marginBottom: 'var(--space-2)' }}>Cities (optional, comma-separated)</label>
            <input type="text" class="input-group" value={preferences.cities_of_interest.join(', ')} onChange={e => setPreferences(prev => ({ ...prev, cities_of_interest: e.target.value.split(',').map(s => s.trim()).filter(Boolean) }))} placeholder="San Francisco, New York, Austin" />
            <p class="input-hint">Leave empty for all cities</p>
          </div>

          <button class="btn btn-primary" style={{ marginTop: 'var(--space-4)' }} onClick={handleSavePreferences} disabled={saving}>
            {saving ? 'Saving...' : 'Save Preferences'}
          </button>
        </div>

        <div style={{ background: 'var(--color-bg-elevated)', borderRadius: 'var(--radius-xl)', padding: 'var(--space-6)', marginBottom: 'var(--space-6)', border: '1px solid var(--color-border)' }}>
          <h2 style={{ marginBottom: 'var(--space-4)', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            Device Credentials
            <button class="btn btn-secondary btn-sm" onClick={() => { setShowDeviceSecret(!showDeviceSecret); setShowRecoveryCode(false); }}>Show / Hide</button>
          </h2>
          <p class="input-hint" style={{ marginBottom: 'var(--space-4)' }}>Your device secret authenticates all requests. Save it in a password manager. The recovery code lets you regain access on a new device (one-time use).</p>

          {showDeviceSecret && deviceSecret && (
            <div class="credential-box" style={{ marginBottom: 'var(--space-4)' }}>
              <h3>Device Secret</h3>
              <code id="deviceSecretDisplay">{deviceSecret}</code>
              <button type="button" class="btn btn-secondary btn-sm" onClick={() => copyToClipboard(deviceSecret, 'Device secret')}>Copy</button>
            </div>
          )}

          {showRecoveryCode && recoveryCode && (
            <div class="credential-box" style={{ marginBottom: 'var(--space-4)' }}>
              <h3>Recovery Code</h3>
              <code id="recoveryCodeDisplay">{recoveryCode}</code>
              <button type="button" class="btn btn-secondary btn-sm" onClick={() => copyToClipboard(recoveryCode, 'Recovery code')}>Copy</button>
            </div>
          )}
        </div>

        <div style={{ background: 'var(--color-bg-elevated)', borderRadius: 'var(--radius-xl)', padding: 'var(--space-6)', border: '1px solid var(--color-border)' }}>
          <button class="btn" style={{ background: 'var(--color-error)', color: 'white', width: '100%' }} onClick={handleLogout}>Log Out</button>
        </div>
      </div>
    </div>
  )
}