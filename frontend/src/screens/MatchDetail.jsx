import { h } from 'preact'
import { useState, useEffect } from 'preact/hooks'
import { setScreen, markScreenReady } from '../app.jsx'
import { api } from '../api.js'
import { Logo } from '../components/Logo.jsx'

export default function MatchDetail({ matchId }) {
  const [match, setMatch] = useState(null)
  const [loading, setLoading] = useState(true)
  const [reporting, setReporting] = useState(false)

  useEffect(() => {
    markScreenReady()
    loadMatch()
  }, [matchId])

  const loadMatch = async () => {
    setLoading(true)
    try {
      const data = await api.matches.get(matchId)
      setMatch(data)
    } catch (err) {
      window.showToast('Failed to load match', 'error')
    } finally {
      setLoading(false)
    }
  }

  const handleUnmatch = async () => {
    if (!window.confirm('Unmatch? This cannot be undone.')) return
    try {
      await api.matches.unmatch(matchId)
      window.showToast('Unmatched')
      setScreen('matches')
    } catch (err) {
      window.showToast(err.message, 'error')
    }
  }

  const handleBlock = async () => {
    if (!window.confirm('Block this user? They will not see your profile and you will not see theirs.')) return
    try {
      await api.blocks.create({ blocked_user_id: match.other_user.id })
      window.showToast('User blocked')
      setScreen('matches')
    } catch (err) {
      window.showToast(err.message, 'error')
    }
  }

  const handleReport = async () => {
    const reason = window.prompt('Reason for reporting (optional):')
    if (reason === null) return
    setReporting(true)
    try {
      await api.reports.create({ reported_user_id: match.other_user.id, reason: reason || undefined })
      window.showToast('Report submitted')
    } catch (err) {
      window.showToast(err.message, 'error')
    } finally {
      setReporting(false)
    }
  }

  if (loading) {
    return (
      <div class="screen active" id="matchDetailScreen">
        <div class="page">
          <div class="loading" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 'var(--space-3)', padding: 'var(--space-12)' }}>
            <div class="loading-spinner"></div>
            <p>Loading...</p>
          </div>
        </div>
      </div>
    )
  }

  if (!match) {
    return (
      <div class="screen active" id="matchDetailScreen">
        <div class="page">
          <div class="empty-state">
            <h3>Match not found</h3>
            <button class="btn btn-primary" style={{ marginTop: 'var(--space-4)' }} onClick={() => setScreen('matches')}>Back to Matches</button>
          </div>
        </div>
      </div>
    )
  }

  const { other_user, profile, match_reasons } = match
  const sharedHtml = profile ? (
    (profile.music?.items?.slice(0, 3) || [])
      .concat(profile.movies?.items?.slice(0, 2) || [])
      .concat(profile.games?.items?.slice(0, 2) || [])
      .concat(profile.books?.items?.slice(0, 2) || [])
      .filter(Boolean)
      .slice(0, 6)
      .map(item => <span class="chip chip-primary" key={item}>{item}</span>)
  ) : null

  const matchReasonsHtml = match_reasons && match_reasons.length > 0 ? (
    <div style={{ marginTop: 'var(--space-6)' }}>
      <h3 class="profile-section-title">Why you matched</h3>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 'var(--space-2)' }}>
        {match_reasons.map((reason, i) => (
          <span class="chip chip-success" key={i}>{reason}</span>
        ))}
      </div>
    </div>
  ) : null

  const initials = other_user?.first_name?.charAt(0).toUpperCase() || '?'
  const matchScore = profile?.simulation_score ?? profile?.taste_score ?? 0

  return (
    <div class="screen active" id="matchDetailScreen">
      <div class="page">
        <button class="btn btn-ghost" style={{ marginBottom: 'var(--space-4)', justifyContent: 'flex-start', width: 'auto' }} onClick={() => setScreen('matches')}>
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5} strokeLinecap="round" strokeLinejoin="round"><line x1="19" y1="12" x2="5" y2="12"></line><polyline points="12 19 5 12 12 5"></polyline></svg>
          Back
        </button>

        <div style={{ display: 'flex', alignItems: 'center', marginBottom: 'var(--space-6)' }}>
          <div class="avatar-xl" style={{ background: 'linear-gradient(135deg, var(--color-accent-soft) 0%, var(--color-bg-muted) 100%)', color: 'var(--color-accent)', marginRight: 'var(--space-4)' }}>{initials}</div>
          <div>
            <h2 style={{ fontSize: 'var(--text-2xl)', fontWeight: 700 }}>{other_user?.first_name || 'Someone'}</h2>
            <p style={{ color: 'var(--color-text-muted)' }}>{other_user?.age}, {other_user?.gender}, {other_user?.city}</p>
          </div>
        </div>

        <div class="badge badge-match" style={{ display: 'inline-flex', marginBottom: 'var(--space-6)', fontSize: 'var(--text-sm)', fontWeight: 600, padding: 'var(--space-2) var(--space-4)' }}>
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5} style={{ marginRight: 'var(--space-1)' }}><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"></path></svg>
          {Math.round(matchScore)}% Compatibility
        </div>

        {profile?.bio && <p style={{ marginBottom: 'var(--space-4)', lineHeight: 'var(--leading-relaxed)' }}>{profile.bio}</p>}

        {sharedHtml && (
          <div style={{ marginBottom: 'var(--space-6)' }}>
            <h3 class="profile-section-title">Shared interests</h3>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 'var(--space-2)' }}>{sharedHtml}</div>
          </div>
        )}

        {matchReasonsHtml}

        <div style={{ marginTop: 'var(--space-8)', paddingTop: 'var(--space-6)', borderTop: '1px solid var(--color-border)', display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
          <button class="btn btn-primary btn-lg" style={{ width: '100%' }}>Start Chat</button>
          <button class="btn btn-outline" style={{ width: '100%' }} onClick={handleUnmatch}>Unmatch</button>
          <button class="btn btn-outline" style={{ width: '100%', color: 'var(--color-error)', borderColor: 'var(--color-error)' }} onClick={handleBlock}>Block</button>
          <button class="btn btn-outline" style={{ width: '100%', color: 'var(--color-warning)', borderColor: 'var(--color-warning)' }} onClick={handleReport} disabled={reporting}>{reporting ? 'Reporting...' : 'Report'}</button>
        </div>
      </div>
    </div>
  )
}