import { h } from 'preact'
import { useState, useEffect } from 'preact/hooks'
import { setScreen, markScreenReady } from '../app.jsx'
import { api } from '../api.js'
import { Logo } from '../components/Logo.jsx'

export default function Matches() {
  const [matches, setMatches] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    markScreenReady()
    loadMatches()
  }, [])

  const loadMatches = async () => {
    setLoading(true)
    try {
      const data = await api.matches.list()
      setMatches(data.matches || [])
    } catch (err) {
      window.showToast('Failed to load matches', 'error')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div class="screen active" id="matchesScreen">
      <div class="page">
        <div class="page-header">
          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)' }}>
            <Logo size={40} />
            <h1 class="page-title">Matches</h1>
          </div>
        </div>
        {loading ? (
          <div class="loading" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 'var(--space-3)', padding: 'var(--space-12)' }}>
            <div class="loading-spinner"></div>
            <p>Loading matches...</p>
          </div>
        ) : matches.length === 0 ? (
          <div class="empty-state" style={{ flex: 1 }}>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.5} style={{ width: 64, height: 64, color: 'var(--color-text-subtle)' }}><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"></path></svg>
            <h3>No matches yet</h3>
            <p style={{ color: 'var(--color-text-muted)', maxWidth: '280px' }}>Keep swiping! When you like someone who likes you back, you'll match.</p>
          </div>
        ) : (
          <div class="matches-list" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
            {matches.map(match => (
              <div class="card match-item" key={match.id} onClick={() => setScreen(`matchDetail/${match.id}`)} style={{ cursor: 'pointer', transition: 'transform var(--transition-fast), box-shadow var(--transition-fast)' }} onMouseDown={(e) => { e.currentTarget.style.transform = 'scale(0.99)'; e.currentTarget.style.boxShadow = 'var(--shadow-md)'; }} onMouseUp={(e) => { e.currentTarget.style.transform = ''; e.currentTarget.style.boxShadow = ''; }} onMouseLeave={(e) => { e.currentTarget.style.transform = ''; e.currentTarget.style.boxShadow = ''; }}>
                <div class="card-body" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-4)', padding: 'var(--space-4)' }}>
                  <div class="match-item-avatar">
                    <div class="avatar-lg" style={{ background: 'linear-gradient(135deg, var(--color-accent-soft) 0%, var(--color-bg-muted) 100%)', color: 'var(--color-accent)' }}>{match.other_user?.first_name?.charAt(0).toUpperCase() || '?'}</div>
                  </div>
                  <div class="match-item-info" style={{ flex: 1, minWidth: 0 }}>
                    <div class="match-item-name" style={{ fontWeight: 600, fontSize: 'var(--text-base)', color: 'var(--color-text)', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{match.other_user?.first_name || 'Someone'}</div>
                    <div class="match-item-meta" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)', marginTop: 'var(--space-1)' }}>
                      <span>{match.other_user?.age}</span>
                      <span>·</span>
                      <span>{match.other_user?.city}</span>
                      <span class="badge badge-match" style={{ marginLeft: 'auto', fontSize: 'var(--text-xs)', fontWeight: 600 }}>{Math.round(match.profile?.simulation_score ?? match.profile?.taste_score ?? 0)}% match</span>
                    </div>
                    <div class="match-item-chips" style={{ display: 'flex', flexWrap: 'wrap', gap: 'var(--space-1)', marginTop: 'var(--space-2)', maxWidth: '200px' }}>
                      {(match.profile?.music?.items?.slice(0, 2) || []).map(item => <span class="chip chip-primary" key={item} style={{ fontSize: 'var(--text-xs)' }}>{item}</span>)}
                    </div>
                  </div>
                  <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" style={{ color: 'var(--color-text-subtle)', flexShrink: 0 }}><polyline points="9 18 15 12 9 6"></polyline></svg>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}