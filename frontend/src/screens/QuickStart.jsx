import { h } from 'preact'
import { useState, useEffect } from 'preact/hooks'
import { setScreen, markScreenReady } from '../app.jsx'
import { api } from '../api.js'

export default function QuickStart() {
  const [formData, setFormData] = useState({
    display_name: '',
    gender: '',
    age: '',
    city: '',
    invite_code: 'dev-invite-123',
    confirmed_adult: false
  })
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    markScreenReady()
  }, [])

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target
    setFormData(prev => ({ ...prev, [name]: type === 'checkbox' ? checked : value }))
    setError('')
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    if (!formData.display_name || !formData.gender || !formData.age || !formData.invite_code || !formData.confirmed_adult) {
      setError('Please fill all required fields')
      return
    }
    if (parseInt(formData.age) < 18) {
      setError('Must be 18 or older')
      return
    }

    setSubmitting(true)
    try {
      const data = {
        ...formData,
        age: parseInt(formData.age),
        confirmed_adult: formData.confirmed_adult
      }
      const result = await api.auth.quickStart(data)
      localStorage.setItem('access_token', result.access_token)
      localStorage.setItem('refresh_token', result.refresh_token || '')
      localStorage.setItem('device_secret', result.device_secret)
      if (result.recovery_code) {
        localStorage.setItem('recovery_code', result.recovery_code)
      }
      setScreen('quickStartResult')
    } catch (err) {
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div class="screen active auth-screen" id="quickStartScreen">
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
      <h1 class="auth-title">Quick Start</h1>
      <p class="auth-subtitle">Create your profile in seconds. You need an invite code.</p>
      <div class="auth-form">
        <form id="quickStartForm" novalidate onSubmit={handleSubmit}>
          {error && <p class="input-error">{error}</p>}
          <div class="input-group">
            <label class="input-label" for="displayName">Display Name</label>
            <input type="text" id="displayName" name="display_name" placeholder="Alex" required maxLength="50" autoComplete="username" value={formData.display_name} onChange={handleChange} />
            <p class="input-hint">This is how others will see you</p>
          </div>
          <div class="input-group">
            <label class="input-label" for="gender">Gender</label>
            <select id="gender" name="gender" required value={formData.gender} onChange={handleChange}>
              <option value="">Select...</option>
              <option value="woman">Woman</option>
              <option value="man">Man</option>
              <option value="nonbinary">Non-binary</option>
              <option value="other">Other</option>
              <option value="prefer_not">Prefer not to say</option>
            </select>
          </div>
          <div class="input-group">
            <label class="input-label" for="age">Age</label>
            <input type="number" id="age" name="age" placeholder="25" required min="18" max="120" autoComplete="off" value={formData.age} onChange={handleChange} />
            <p class="input-hint">Must be 18 or older</p>
          </div>
          <div class="input-group">
            <label class="input-label" for="city">City (optional)</label>
            <input type="text" id="city" name="city" placeholder="San Francisco" maxLength="100" autoComplete="address-level2" value={formData.city} onChange={handleChange} />
          </div>
          <div class="input-group">
            <label class="input-label" for="inviteCode">Invite Code</label>
            <input type="text" id="inviteCode" name="invite_code" placeholder="dev-invite-123" required maxLength="50" autoComplete="off" value={formData.invite_code} onChange={handleChange} />
          </div>
          <div class="input-group checkbox-group">
            <input type="checkbox" id="confirmedAdult" name="confirmed_adult" required checked={formData.confirmed_adult} onChange={handleChange} />
            <label htmlFor="confirmedAdult">I confirm I am 18 years or older</label>
          </div>
          <button type="submit" class="btn btn-primary btn-block" disabled={submitting}>{submitting ? 'Creating account...' : 'Create Account'}</button>
        </form>
      </div>
      <p class="auth-footer"><a href="#" onClick={(e) => { e.preventDefault(); setScreen('welcome'); }}>Back to welcome</a></p>
    </div>
  )
}