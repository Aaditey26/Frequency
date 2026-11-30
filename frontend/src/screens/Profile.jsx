import { h } from 'preact'
import { useState, useEffect } from 'preact/hooks'
import { setScreen, markScreenReady, user } from '../app.jsx'
import { api } from '../api.js'
import { Logo } from '../components/Logo.jsx'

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
    const label = category.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase())
    return (
      <div style={{ marginBottom: 'var(--space-5)' }}>
        <h4 class="profile-section-title">{label}</h4>
        <div class="taste-tags">
          {data.items.map(item => (
            <span class="chip chip-primary" key={item}>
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
          <div class="loading" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 'var(--space-3)', padding: 'var(--space-12)' }}>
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
        <h1 class="page-title">Your Profile</h1>

        <div class="card" style={{ marginBottom: 'var(--space-5)' }}>
          <div class="card-body">
            <div style={{ display: 'flex', alignItems: 'center', marginBottom: 'var(--space-4)' }}>
              <div class="avatar-xl" style={{ background: 'linear-gradient(135deg, var(--color-accent-soft) 0%, var(--color-bg-muted) 100%)', color: 'var(--color-accent)' }}>{profile?.first_name?.charAt(0).toUpperCase() || '?'}</div>
              <div>
                <h2 style={{ fontSize: 'var(--text-2xl)', fontWeight: 700 }}>{profile?.first_name || '—'}</h2>
                <p style={{ color: 'var(--color-text-muted)' }}>{profile?.age}, {profile?.gender}, {profile?.city}</p>
              </div>
            </div>
            {profile?.bio && <p style={{ lineHeight: 'var(--leading-relaxed)' }}>{profile.bio}</p>}
          </div>
        </div>

        <div class="card" style={{ marginBottom: 'var(--space-5)' }}>
          <div class="card-header">
            <h3 class="profile-section-title">Your Tastes</h3>
          </div>
          <div class="card-body">
            {profile && Object.entries(profile).map(([key, value]) => {
              if (['id', 'user_id', 'first_name', 'bio', 'age', 'gender', 'city', 'created_at', 'updated_at'].includes(key)) return null
              return renderTasteSection(key, value)
            })}
            {Object.keys(profile || {}).filter(k => !['id', 'user_id', 'first_name', 'bio', 'age', 'gender', 'city', 'created_at', 'updated_at'].includes(k)).length === 0 && (
              <p style={{ color: 'var(--color-text-muted)', textAlign: 'center', padding: 'var(--space-4)' }}>No tastes added yet. Go to onboarding to add some.</p>
            )}
          </div>
        </div>

        <div class="card" style={{ marginBottom: 'var(--space-5)' }}>
          <div class="card-header">
            <h3 class="profile-section-title">Emotional Profile <span style={{ fontWeight: 400, fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>(private — never shared)</span></h3>
          </div>
          <div class="card-body">
            {emotional?.easy_situations?.length ? (
              <div style={{ marginBottom: 'var(--space-5)' }}>
                <h4 class="profile-section-title">Easy / Energizing</h4>
                <div class="taste-tags">
                  {emotional.easy_situations.map(s => <span class="chip chip-success" key={s}>{s}</span>)}
                </div>
              </div>
            ) : null}
            {emotional?.hard_situations?.length ? (
              <div>
                <h4 class="profile-section-title">Hard / Draining</h4>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
                  {emotional.hard_situations.map((hs, i) => (
                    <div key={i} class="card" style={{ background: 'var(--color-bg-muted)' }}>
                      <div class="card-body" style={{ padding: 'var(--space-4)' }}>
                        <div style={{ fontWeight: 600 }}>{hs.situation}</div>
                        <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)', marginTop: 'var(--space-1)' }}>
                          Difficulty: {hs.trait_rating}/5 — Helps: {hs.what_helps}
                        </div>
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
        </div>

        <div class="card" style={{ background: 'var(--color-error-bg)', borderColor: 'var(--color-error)' }}>
          <div class="card-header">
            <h3 class="profile-section-title" style={{ color: 'var(--color-error)' }}>Danger Zone</h3>
          </div>
          <div class="card-body">
            <p style={{ color: 'var(--color-text-muted)', marginBottom: 'var(--space-4)' }}>Deleting your profile permanently removes all your data: profile, tastes, emotional profile, matches, and swipe history. This cannot be undone.</p>
            <button class="btn btn-danger btn-block" onClick={handleDeleteProfile} disabled={deleting}>
              {deleting ? 'Deleting...' : 'Delete My Profile'}
            </button>
          </div>
        </div>

        <style jsx>{`
          .taste-tags {
            display: flex;
            flex-wrap: wrap;
            gap: var(--space-2);
          }
          .chip-primary {
            background: var(--color-accent-soft);
            border-color: var(--color-accent);
            color: var(--color-accent);
          }
          .chip-success {
            background: var(--color-success-soft);
            border-color: var(--color-success);
            color: var(--color-success);
          }
        `}</style>
      </div>
    </div>
  )
}