import { h } from 'preact'
import { useState, useEffect } from 'preact/hooks'
import { setScreen, markScreenReady } from '../app.jsx'
import { api } from '../api.js'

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
          <div class="loading" style={{ display: 'flex' }}>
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
          <div class="empty-state" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', padding: 'var(--space-12)' }}>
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
      <h3 style={{ marginBottom: 'var(--space-3)' }}>Why you matched</h3>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 'var(--space-2)' }}>
        {match_reasons.map((reason, i) => (
          <span class="chip" key={i} style={{ background: 'var(--color-success-bg)', color: 'var(--color-success)' }}>{reason}</span>
        ))}
      </div>
    </div>
  ) : null

  return (
    <div class="screen active" id="matchDetailScreen">
      <div class="page">
        <button class="btn btn-secondary" style={{ marginBottom: 'var(--space-4)' }} onClick={() => setScreen('matches')}>← Back</button>

        <div style={{ display: 'flex', alignItems: 'center', marginBottom: 'var(--space-6)' }}>
          <div style={{ width: 80, height: 80, borderRadius: '50%', background: 'linear-gradient(135deg, var(--color-accent-light) 0%, var(--color-bg-muted) 100%)', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--color-text-muted)', fontSize: 36, fontWeight: 700, marginRight: 'var(--space-4)' }}>{other_user?.first_name?.charAt(0).toUpperCase() || '?'}</div>
          <div>
            <h2 style={{ fontSize: 'var(--text-2xl)', fontWeight: 700 }}>{other_user?.first_name || 'Someone'}</h2>
            <p style={{ color: 'var(--color-text-muted)' }}>{other_user?.age}, {other_user?.gender}, {other_user?.city}</p>
          </div>
        </div>

        {profile?.bio && <p style={{ marginBottom: 'var(--space-4)', lineHeight: 'var(--leading-relaxed)' }}>{profile.bio}</p>}

        {sharedHtml && (
          <div style={{ marginBottom: 'var(--space-6)' }}>
            <h3 style={{ marginBottom: 'var(--space-3)', fontSize: 'var(--text-base)' }}>Shared interests</h3>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 'var(--space-2)' }}>{sharedHtml}</div>
          </div>
        )}

        {matchReasonsHtml}

        <div style={{ marginTop: 'var(--space-8)', paddingTop: 'var(--space-6)', borderTop: '1px solid var(--color-border)', display: 'flex', gap: 'var(--space-3)', flexWrap: 'wrap' }}>
          <button class="btn btn-primary" style={{ flex: 1, minWidth: 140 }}>Start Chat</button>
          <button class="btn btn-secondary" style={{ flex: 1, minWidth: 140 }} onClick={handleUnmatch}>Unmatch</button>
          <button class="btn btn-secondary" style={{ flex: 1, minWidth: 140 }} onClick={handleBlock}>Block</button>
          <button class="btn btn-secondary" style={{ flex: 1, minWidth: 140 }} onClick={handleReport} disabled={reporting}>{reporting ? 'Reporting...' : 'Report'}</button>
        </div>
      </div>
    </div>
  )
}