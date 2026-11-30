import { h } from 'preact'
import { useState, useEffect, useRef } from 'preact/hooks'
import { setScreen, markScreenReady, setUser } from '../app.jsx'
import { api } from '../api.js'
import { Logo } from '../components/Logo.jsx'

export default function QuickStart() {
  const formRef = useRef(null)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [fieldErrors, setFieldErrors] = useState({})
  const [touched, setTouched] = useState({})

  useEffect(() => {
    markScreenReady()
  }, [])

  const validateField = (name, value) => {
    switch (name) {
      case 'display_name':
        if (!value.trim()) return 'Display name is required'
        if (value.length > 50) return 'Must be 50 characters or less'
        break
      case 'gender':
        if (!value) return 'Please select your gender'
        break
      case 'age':
        if (!value) return 'Age is required'
        const age = parseInt(value)
        if (isNaN(age) || age < 18) return 'Must be 18 or older'
        if (age > 120) return 'Please enter a valid age'
        break
      case 'invite_code':
        if (!value.trim()) return 'Invite code is required'
        break
      case 'confirmed_adult':
        if (!value) return 'You must confirm you are 18 or older'
        break
    }
    return ''
  }

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target
    const fieldValue = type === 'checkbox' ? checked : value
    setTouched(prev => ({ ...prev, [name]: true }))
    const fieldError = validateField(name, fieldValue)
    setFieldErrors(prev => ({ ...prev, [name]: fieldError }))
    if (error) setError('')
  }

  const handleBlur = (e) => {
    const { name, value, type, checked } = e.target
    const fieldValue = type === 'checkbox' ? checked : value
    setTouched(prev => ({ ...prev, [name]: true }))
    const fieldError = validateField(name, fieldValue)
    setFieldErrors(prev => ({ ...prev, [name]: fieldError }))
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')

    const form = formRef.current
    if (!form) return

    const formData = new FormData(form)
    const data = {
      display_name: formData.get('display_name'),
      gender: formData.get('gender'),
      age: formData.get('age'),
      city: formData.get('city'),
      invite_code: formData.get('invite_code'),
      confirmed_adult: formData.get('confirmed_adult') === 'on'
    }

    const errors = {}
    Object.keys(data).forEach(key => {
      const fieldError = validateField(key, data[key])
      if (fieldError) errors[key] = fieldError
    })

    if (Object.keys(errors).length > 0) {
      setFieldErrors(errors)
      setTouched(Object.keys(errors).reduce((acc, key) => ({ ...acc, [key]: true }), {}))
      setError('Please fix the errors above')
      return
    }

    setSubmitting(true)
    try {
      const submitData = {
        ...data,
        age: parseInt(data.age),
        confirmed_adult: data.confirmed_adult
      }
      const result = await api.auth.quickStart(submitData)
      localStorage.setItem('access_token', result.access_token)
      localStorage.setItem('refresh_token', result.refresh_token || '')
      localStorage.setItem('device_secret', result.device_secret)
      localStorage.setItem('user_display_name', result.display_name || data.display_name)
      if (result.recovery_code) {
        localStorage.setItem('recovery_code', result.recovery_code)
      }
      setUser({ id: result.user_id, first_name: result.display_name || data.display_name })
      setScreen('quickStartResult')
    } catch (err) {
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  const showError = (name) => touched[name] && fieldErrors[name]

  return (
    <div class="screen active auth-screen" id="quickStartScreen">
      <div class="welcome-content entrance-stagger" style={{ flex: 1, padding: 'var(--space-8) var(--space-4)' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 'var(--space-3)', marginBottom: 'var(--space-6)' }}>
          <Logo size={64} />
          <span style={{ fontSize: 'var(--text-3xl)', fontWeight: 600, letterSpacing: '-0.02em' }}>frequency</span>
        </div>
        <h1 class="auth-title">Create Account</h1>
        <p class="auth-subtitle">Takes less than a minute. You need an invite code.</p>
        <div class="auth-form">
          <form ref={formRef} id="quickStartForm" novalidate onSubmit={handleSubmit}>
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
              <label class="input-label" for="displayName">Display Name</label>
              <input
                type="text"
                id="displayName"
                name="display_name"
                class="input-field"
                placeholder="Alex"
                required
                maxLength="50"
                autoComplete="username"
                defaultValue=""
                onChange={handleChange}
                onBlur={handleBlur}
                aria-invalid={showError('display_name') ? 'true' : 'false'}
                aria-describedby={showError('display_name') ? 'displayNameError' : undefined}
              />
              {showError('display_name') && <p id="displayNameError" class="input-error">{fieldErrors.display_name}</p>}
              <p class="input-hint">This is how others will see you</p>
            </div>
            <div class="input-group">
              <label class="input-label" for="gender">Gender</label>
              <select
                id="gender"
                name="gender"
                class="input-field"
                required
                defaultValue=""
                onChange={handleChange}
                onBlur={handleBlur}
                aria-invalid={showError('gender') ? 'true' : 'false'}
                aria-describedby={showError('gender') ? 'genderError' : undefined}
              >
                <option value="">Select...</option>
                <option value="woman">Woman</option>
                <option value="man">Man</option>
                <option value="nonbinary">Non-binary</option>
                <option value="other">Other</option>
                <option value="prefer_not">Prefer not to say</option>
              </select>
              {showError('gender') && <p id="genderError" class="input-error">{fieldErrors.gender}</p>}
            </div>
            <div class="input-group">
              <label class="input-label" for="age">Age</label>
              <input
                type="number"
                id="age"
                name="age"
                class="input-field"
                placeholder="25"
                required
                min="18"
                max="120"
                autoComplete="off"
                defaultValue=""
                onChange={handleChange}
                onBlur={handleBlur}
                aria-invalid={showError('age') ? 'true' : 'false'}
                aria-describedby={showError('age') ? 'ageError' : undefined}
              />
              {showError('age') && <p id="ageError" class="input-error">{fieldErrors.age}</p>}
              <p class="input-hint">Must be 18 or older</p>
            </div>
            <div class="input-group">
              <label class="input-label" for="city">City (optional)</label>
              <input
                type="text"
                id="city"
                name="city"
                class="input-field"
                placeholder="San Francisco"
                maxLength="100"
                autoComplete="address-level2"
                defaultValue=""
                onChange={handleChange}
                onBlur={handleBlur}
              />
            </div>
            <div class="input-group">
              <label class="input-label" for="inviteCode">Invite Code</label>
              <input
                type="text"
                id="inviteCode"
                name="invite_code"
                class="input-field"
                placeholder="dev-invite-123"
                required
                maxLength="50"
                autoComplete="off"
                defaultValue=""
                onChange={handleChange}
                onBlur={handleBlur}
                aria-invalid={showError('invite_code') ? 'true' : 'false'}
                aria-describedby={showError('invite_code') ? 'inviteCodeError' : undefined}
              />
              {showError('invite_code') && <p id="inviteCodeError" class="input-error">{fieldErrors.invite_code}</p>}
            </div>
            <div class="input-group checkbox-row">
              <input
                type="checkbox"
                id="confirmedAdult"
                name="confirmed_adult"
                required
                defaultChecked={false}
                onChange={handleChange}
                onBlur={handleBlur}
                aria-invalid={showError('confirmed_adult') ? 'true' : 'false'}
                aria-describedby={showError('confirmed_adult') ? 'confirmedAdultError' : undefined}
              />
              <label htmlFor="confirmedAdult">I confirm I am 18 years or older</label>
            </div>
            {showError('confirmed_adult') && <p id="confirmedAdultError" class="input-error" style={{ marginLeft: 'calc(22px + var(--space-3))' }}>{fieldErrors.confirmed_adult}</p>}
            <button type="submit" class="btn btn-primary btn-block btn-lg" disabled={submitting} style={{ marginTop: 'var(--space-3)' }}>
              {submitting ? 'Creating account...' : 'Create Account'}
            </button>
          </form>
        </div>
        <p class="auth-footer"><a href="#" onClick={(e) => { e.preventDefault(); setScreen('welcome'); }}>Back to welcome</a></p>
      </div>
    </div>
  )
}