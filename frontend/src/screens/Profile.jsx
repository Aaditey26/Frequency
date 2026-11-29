import { h } from 'preact'
import { useState, useEffect } from 'preact/hooks'
import { setScreen, markScreenReady, user } from '../app.jsx'
import { api } from '../api.js'

export default function Profile() {
  const [profile, setProfile] = useState(null)
  const [emotional, setEmotional] = useState(null)
  const [loading, setLoading] = useState(true)
  const [deleting, setDeleting] = useState(false)

  useEffect(() => {
    markScreenReady()
    loadData()
  }, [])

  const loadData = async () => {
    setLoading(true)
    try {
      const [profileData, emotionalData] = await Promise.all([
        api.profile.get(),
        api.emotional.get().catch(() => null),
      ])
      setProfile(profileData)
      setEmotional(emotionalData)
    } catch (err) {
      window.showToast('Failed to load profile', 'error')
    } finally {
      setLoading(false)
    }
  }

  const handleDeleteProfile = async () => {
    if (!window.confirm('Delete your profile? This permanently removes all your data and cannot be undone.')) return
    if (!window.confirm('Are you absolutely sure? Type "DELETE" to confirm.')) return
    const confirmText = window.prompt('Type DELETE to confirm:')
    if (confirmText !== 'DELETE') return

    setDeleting(true)
    try {
      await api.auth.deleteMe()
      localStorage.clear()
      window.showToast('Profile deleted')
      setScreen('welcome')
    } catch (err) {
      window.showToast(err.message, 'error')
    } finally {
      setDeleting(false)
    }
  }

  const renderTasteSection = (category, data) => {
    if (!data?.items?.length) return null
    return (
      <div style={{ marginBottom: 'var(--space-4)' }}>
        <h4 style={{ fontSize: 'var(--text-sm)', fontWeight: 600, textTransform: 'capitalize', marginBottom: 'var(--space-2)', color: 'var(--color-text-muted)' }}>{category.replace('_', ' ')}</h4>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 'var(--space-2)' }}>
          {data.items.map(item => (
            <span class="chip" key={item} style={{ background: 'var(--color-accent-light)', color: 'var(--color-accent)' }}>
              {item} {data.weights?.[item] && <span style={{ opacity: 0.6, marginLeft: 4 }}>{data.weights[item]}/5</span>}
            </span>
          ))}
        </div>
      </div>
    )
  }

  if (loading) {
    return (
      <div class="screen active" id="profileScreen">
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
    <div class="screen active" id="profileScreen">
      <div class="page">
        <h1 style={{ marginBottom: 'var(--space-6)' }}>Your Profile</h1>

        <div style={{ background: 'var(--color-bg-elevated)', borderRadius: 'var(--radius-xl)', padding: 'var(--space-6)', marginBottom: 'var(--space-6)', border: '1px solid var(--color-border)' }}>
          <div style={{ display: 'flex', alignItems: 'center', marginBottom: 'var(--space-4)' }}>
            <div style={{ width: 64, height: 64, borderRadius: '50%', background: 'linear-gradient(135deg, var(--color-accent-light) 0%, var(--color-bg-muted) 100%)', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--color-text-muted)', fontSize: 28, fontWeight: 700, marginRight: 'var(--space-4)' }}>{profile?.first_name?.charAt(0).toUpperCase() || '?'}</div>
            <div>
              <h2 style={{ fontSize: 'var(--text-xl)', fontWeight: 700 }}>{profile?.first_name || '—'}</h2>
              <p style={{ color: 'var(--color-text-muted)' }}>{profile?.age}, {profile?.gender}, {profile?.city}</p>
            </div>
          </div>
          {profile?.bio && <p style={{ lineHeight: 'var(--leading-relaxed)' }}>{profile.bio}</p>}
        </div>

        <div style={{ background: 'var(--color-bg-elevated)', borderRadius: 'var(--radius-xl)', padding: 'var(--space-6)', marginBottom: 'var(--space-6)', border: '1px solid var(--color-border)' }}>
          <h3 style={{ marginBottom: 'var(--space-4)' }}>Your Tastes</h3>
          {profile && Object.entries(profile).map(([key, value]) => {
            if (['id', 'user_id', 'first_name', 'bio', 'age', 'gender', 'city', 'created_at', 'updated_at'].includes(key)) return null
            return renderTasteSection(key, value)
          })}
          {Object.keys(profile || {}).filter(k => !['id', 'user_id', 'first_name', 'bio', 'age', 'gender', 'city', 'created_at', 'updated_at'].includes(k)).length === 0 && (
            <p style={{ color: 'var(--color-text-muted)', textAlign: 'center', padding: 'var(--space-4)' }}>No tastes added yet. Go to onboarding to add some.</p>
          )}
        </div>

        <div style={{ background: 'var(--color-bg-elevated)', borderRadius: 'var(--radius-xl)', padding: 'var(--space-6)', marginBottom: 'var(--space-6)', border: '1px solid var(--color-border)' }}>
          <h3 style={{ marginBottom: 'var(--space-4)' }}>Emotional Profile <span style={{ fontWeight: 400, fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>(private — never shared)</span></h3>
          {emotional?.easy_situations?.length ? (
            <div style={{ marginBottom: 'var(--space-4)' }}>
              <h4 style={{ fontSize: 'var(--text-sm)', fontWeight: 600, marginBottom: 'var(--space-2)', color: 'var(--color-text-muted)' }}>Easy / Energizing</h4>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 'var(--space-2)' }}>
                {emotional.easy_situations.map(s => <span class="chip" key={s} style={{ background: 'var(--color-success-bg)', color: 'var(--color-success)' }}>{s}</span>)}
              </div>
            </div>
          ) : null}
          {emotional?.hard_situations?.length ? (
            <div>
              <h4 style={{ fontSize: 'var(--text-sm)', fontWeight: 600, marginBottom: 'var(--space-2)', color: 'var(--color-text-muted)' }}>Hard / Draining</h4>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
                {emotional.hard_situations.map((hs, i) => (
                  <div key={i} style={{ padding: 'var(--space-3)', background: 'var(--color-bg-muted)', borderRadius: 'var(--radius-md)' }}>
                    <div style={{ fontWeight: 500 }}>{hs.situation}</div>
                    <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)', marginTop: 2 }}>
                      Difficulty: {hs.trait_rating}/5 — Helps: {hs.what_helps}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : null}
          {!emotional?.easy_situations?.length && !emotional?.hard_situations?.length && (
            <p style={{ color: 'var(--color-text-muted)', textAlign: 'center', padding: 'var(--space-4)' }}>No emotional profile yet. Add one in onboarding to improve match quality.</p>
          )}
        </div>

        <div style={{ background: 'var(--color-error-bg)', borderRadius: 'var(--radius-xl)', padding: 'var(--space-6)', border: `1px solid ${'var(--color-error)'}` }}>
          <h3 style={{ color: 'var(--color-error)', marginBottom: 'var(--space-3)' }}>Danger Zone</h3>
          <p style={{ color: 'var(--color-text-muted)', marginBottom: 'var(--space-4)' }}>Deleting your profile permanently removes all your data: profile, tastes, emotional profile, matches, and swipe history. This cannot be undone.</p>
          <button class="btn" style={{ background: 'var(--color-error)', color: 'white' }} onClick={handleDeleteProfile} disabled={deleting}>
            {deleting ? 'Deleting...' : 'Delete My Profile'}
          </button>
        </div>
      </div>
    </div>
  )
}