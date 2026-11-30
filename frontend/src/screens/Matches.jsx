import { h } from 'preact'
import { useState, useEffect } from 'preact/hooks'
import { setScreen, markScreenReady } from '../app.jsx'
import { api } from '../api.js'

const LOGO_SVG = (
  <svg viewBox="0 0 128 128" fill="none" xmlns="http://www.w3.org/2000/svg" style={{width: 40, height: 40, marginBottom: 'var(--space-3)'}}>
    <rect width="128" height="128" rx="28" fill="var(--color-accent)"/>
    <path d="M32 64 Q32 40 56 40 Q80 40 80 64 Q80 88 56 88 Q32 88 32 64 Z" fill="none" stroke="white" strokeWidth="6" strokeLinecap="round" strokeLinejoin="round" opacity="0.9"/>
    <path d="M72 64 Q72 48 88 48 Q104 48 104 64 Q104 80 88 80 Q72 80 72 64 Z" fill="none" stroke="white" strokeWidth="6" strokeLinecap="round" strokeLinejoin="round" opacity="0.9"/>
    <path d="M56 40 Q56 24 72 24 Q88 24 88 40" fill="none" stroke="white" strokeWidth="6" strokeLinecap="round" strokeLinejoin="round" opacity="0.9"/>
    <path d="M72 88 Q72 104 88 104 Q104 104 104 88" fill="none" stroke="white" strokeWidth="6" strokeLinecap="round" strokeLinejoin="round" opacity="0.9"/>
    <circle cx="44" cy="52" r="3" fill="white" opacity="0.9"/>
    <circle cx="44" cy="76" r="3" fill="white" opacity="0.9"/>
    <circle cx="96" cy="52" r="3" fill="white" opacity="0.9"/>
    <circle cx="96" cy="76" r="3" fill="white" opacity="0.9"/>
  </svg>
)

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
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 'var(--space-6)' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)' }}>
            {LOGO_SVG}
            <h1 class="page-title">Matches</h1>
          </div>
        </div>
        {loading ? (
          <div class="loading" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 'var(--space-3)', padding: 'var(--space-12)' }}>
            <div class="loading-spinner"></div>
            <p>Loading matches...</p>
          </div>
        ) : matches.length === 0 ? (
          <div class="empty-state">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.5} style={{ width: 64, height: 64 }}><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"></path></svg>
            <h3>No matches yet</h3>
            <p style={{ color: 'var(--color-text-muted)' }}>Keep swiping! When you like someone who likes you back, you'll match.</p>
          </div>
        ) : (
          <div class="matches-list" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
            {matches.map(match => (
              <div class="match-item" key={match.id} onClick={() => setScreen(`matchDetail/${match.id}`)}>
                <div class="match-item-avatar">
                  <div class="avatar-lg" style={{ background: 'linear-gradient(135deg, var(--color-accent-light) 0%, var(--color-bg-muted) 100%)' }}>{match.other_user?.first_name?.charAt(0).toUpperCase() || '?'}</div>
                </div>
                <div class="match-item-info">
                  <div class="match-item-name">{match.other_user?.first_name || 'Someone'}</div>
                  <div class="match-item-meta">
                    <span>{match.other_user?.age}</span>
                    <span>·</span>
                    <span>{match.other_user?.city}</span>
                    <span class="match-item-score">{Math.round(match.profile?.simulation_score ?? match.profile?.taste_score ?? 0)}% match</span>
                  </div>
                  <div class="match-item-chips">
                    {(match.profile?.music?.items?.slice(0, 2) || []).map(item => <span class="chip chip-primary" key={item}>{item}</span>)}
                  </div>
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