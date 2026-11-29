import { h } from 'preact'
import { useState, useEffect } from 'preact/hooks'
import { setScreen, markScreenReady } from '../app.jsx'
import { api } from '../api.js'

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
        <h1 style={{ marginBottom: 'var(--space-4)' }}>Matches</h1>
        {loading ? (
          <div class="loading" style={{ display: 'flex' }}>
            <div class="loading-spinner"></div>
            <p>Loading matches...</p>
          </div>
        ) : matches.length === 0 ? (
          <div class="empty-state" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', padding: 'var(--space-12)', textAlign: 'center' }}>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.5} style={{ width: 64, height: 64, marginBottom: 'var(--space-4)' }}><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"></path></svg>
            <h3>No matches yet</h3>
            <p style={{ color: 'var(--color-text-muted)' }}>Keep swiping! When you like someone who likes you back, you'll match.</p>
          </div>
        ) : (
          <div class="matches-list" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
            {matches.map(match => (
              <div class="match-item" key={match.id} style={{ display: 'flex', alignItems: 'center', padding: 'var(--space-4)', background: 'var(--color-bg-elevated)', borderRadius: 'var(--radius-lg)', cursor: 'pointer', border: '1px solid var(--color-border)', transition: 'background var(--transition-fast)' }} onClick={() => setScreen(`matchDetail/${match.id}`)}>
                <div style={{ width: 56, height: 56, borderRadius: '50%', background: 'linear-gradient(135deg, var(--color-accent-light) 0%, var(--color-bg-muted) 100%)', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--color-text-muted)', fontSize: 24, fontWeight: 700, marginRight: 'var(--space-4)' }}>{match.other_user?.first_name?.charAt(0).toUpperCase() || '?'}</div>
                <div style={{ flex: 1 }}>
                  <h3 style={{ fontSize: 'var(--text-lg)', fontWeight: 600 }}>{match.other_user?.first_name || 'Someone'}</h3>
                  <p style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)' }}>{match.other_user?.age}, {match.other_user?.city}</p>
                </div>
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round"><polyline points="9 18 15 12 9 6"></polyline></svg>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}