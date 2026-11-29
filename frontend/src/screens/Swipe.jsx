import { h } from 'preact'
import { useState, useEffect, useRef, useCallback } from 'preact/hooks'
import { setScreen, markScreenReady, user } from '../app.jsx'
import { api } from '../api.js'

export default function Swipe() {
  const [candidate, setCandidate] = useState(null)
  const [loading, setLoading] = useState(false)
  const [empty, setEmpty] = useState(false)
  const [swiping, setSwiping] = useState(false)
  const cardRef = useRef(null)
  const [dragState, setDragState] = useState({ isDragging: false, startX: 0, currentX: 0, startTime: 0 })

  useEffect(() => {
    markScreenReady()
    loadFeed()
  }, [])

  const loadFeed = async () => {
    setLoading(true)
    setEmpty(false)
    try {
      const feed = await api.feed.get({ limit: 1 })
      if (feed.items?.length > 0) {
        setCandidate(feed.items[0])
        setEmpty(false)
      } else {
        setCandidate(null)
        setEmpty(true)
      }
    } catch (err) {
      window.showToast('Failed to load feed', 'error')
      setEmpty(true)
    } finally {
      setLoading(false)
    }
  }

  const handleSwipe = useCallback(async (direction) => {
    if (!candidate || swiping) return
    setSwiping(true)
    try {
      const result = await api.swipe.swipe({
        swiped_user_id: candidate.user.id,
        direction,
      })
      if (result.is_match) {
        window.showToast(`🎉 It's a match with ${result.match?.other_user?.first_name || 'someone'}!`, 'success')
        setTimeout(() => setScreen('matches'), 1500)
      } else {
        loadFeed()
      }
    } catch (err) {
      window.showToast(err.message, 'error')
    } finally {
      setSwiping(false)
    }
  }, [candidate, swiping])

  const handleDragStart = (clientX) => {
    if (swiping) return
    setDragState({ isDragging: true, startX: clientX, currentX: 0, startTime: Date.now() })
    if (cardRef.current) {
      cardRef.current.style.transition = 'none'
      cardRef.current.style.willChange = 'transform'
    }
  }

  const handleDragMove = (clientX) => {
    if (!dragState.isDragging || swiping) return
    const currentX = clientX - dragState.startX
    const maxSwipe = window.innerWidth * 0.4
    const clampedX = Math.max(-maxSwipe, Math.min(maxSwipe, currentX))
    const rotation = clampedX / maxSwipe * 25
    setDragState(prev => ({ ...prev, currentX: clampedX }))
    if (cardRef.current) {
      cardRef.current.style.transform = `translateX(${clampedX}px) rotate(${rotation}deg)`
      if (Math.abs(clampedX) > 60) {
        cardRef.current.style.boxShadow = clampedX > 0 ? '0 12px 40px rgba(16, 185, 129, 0.3)' : '0 12px 40px rgba(239, 68, 68, 0.3)'
      }
    }
  }

  const handleDragEnd = () => {
    if (!dragState.isDragging || swiping) return
    const { currentX, startTime } = dragState
    setDragState(prev => ({ ...prev, isDragging: false }))
    if (cardRef.current) {
      cardRef.current.style.transition = 'transform 0.3s cubic-bezier(0.16, 1, 0.3, 1)'
      cardRef.current.style.willChange = 'auto'
      cardRef.current.style.transform = ''
      cardRef.current.style.boxShadow = ''
    }
    const threshold = window.innerWidth * 0.25
    const velocity = Math.abs(currentX) / (Date.now() - startTime)
    const shouldSwipe = Math.abs(currentX) > threshold || velocity > 0.5
    if (shouldSwipe && Math.abs(currentX) > 60) {
      const direction = currentX > 0 ? 'right' : 'left'
      // Animate then swipe
      if (cardRef.current) {
        cardRef.current.classList.add(`swiping-${direction}`)
        setTimeout(() => handleSwipe(direction), 250)
      } else {
        handleSwipe(direction)
      }
    }
  }

  // Mouse events
  useEffect(() => {
    const handleMouseMove = (e) => handleDragMove(e.clientX)
    const handleMouseUp = () => handleDragEnd()
    window.addEventListener('mousemove', handleMouseMove)
    window.addEventListener('mouseup', handleMouseUp)
    return () => {
      window.removeEventListener('mousemove', handleMouseMove)
      window.removeEventListener('mouseup', handleMouseUp)
    }
  }, [dragState.isDragging, swiping])

  // Touch events
  useEffect(() => {
    const handleTouchMove = (e) => handleDragMove(e.touches[0].clientX)
    const handleTouchEnd = () => handleDragEnd()
    window.addEventListener('touchmove', handleTouchMove, { passive: true })
    window.addEventListener('touchend', handleTouchEnd)
    return () => {
      window.removeEventListener('touchmove', handleTouchMove)
      window.removeEventListener('touchend', handleTouchEnd)
    }
  }, [dragState.isDragging, swiping])

  // Keyboard support
  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') return
      if (swiping) return
      if (e.key === 'ArrowLeft') handleSwipe('left')
      else if (e.key === 'ArrowRight') handleSwipe('right')
      else if (e.key === 'ArrowUp') handleSwipe('super')
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [swiping])

  const sharedHtml = candidate?.profile ? (
    (candidate.profile.music?.items?.slice(0, 3) || [])
      .concat(candidate.profile.movies?.items?.slice(0, 2) || [])
      .concat(candidate.profile.games?.items?.slice(0, 2) || [])
      .concat(candidate.profile.books?.items?.slice(0, 2) || [])
      .filter(Boolean)
      .slice(0, 6)
      .map(item => <span class="chip chip-primary" key={item}>{item}</span>)
  ) : null

  const starters = [
    `What's your favorite ${candidate?.profile?.music?.items?.[0] || 'song'} lately?`,
    `I see you like ${candidate?.profile?.movies?.items?.[0] || candidate?.profile?.games?.items?.[0] || 'that'} — what got you into it?`,
    `Best ${candidate?.profile?.travel?.items?.[0] || 'trip'} you've ever taken?`,
    `If you could master any skill instantly, what would it be?`,
    `What's a small thing that made your day recently?`,
  ]
  const starter = starters[Math.floor(Math.random() * starters.length)]
  const initials = candidate?.user?.first_name?.charAt(0).toUpperCase() || '?'
  const score = candidate?.simulation_score ?? candidate?.taste_score ?? 0

  return (
    <div class="screen active" id="swipeScreen">
      <div class="page" style={{ paddingBottom: 'calc(var(--space-8) + 80px)' }}>
        <div id="cardContainer">
          {candidate && (
            <div
              ref={cardRef}
              class="swipe-card"
              id="swipeCard"
              role="button"
              tabIndex={0}
              aria-label={`${candidate.user.first_name}, ${candidate.user.age}, ${Math.round(score)}% match`}
              onMouseDown={(e) => handleDragStart(e.clientX)}
              onTouchStart={(e) => handleDragStart(e.touches[0].clientX)}
            >
              <div class="swipe-card-image" style={{ background: 'linear-gradient(135deg, var(--color-accent-light) 0%, var(--color-bg-muted) 100%)', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--color-text-muted)', fontSize: '64px', fontWeight: 700 }}>{initials}</div>
              <div class="swipe-card-content">
                <div class="swipe-card-header">
                  <div>
                    <h2 class="swipe-card-name">{candidate.user.first_name}<span class="swipe-card-age">{candidate.user.age}</span></h2>
                    <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)', marginTop: '4px' }}>{candidate.user.city} · {candidate.user.gender}</div>
                  </div>
                  <span class="swipe-card-match">{Math.round(score)}% match</span>
                </div>
                {candidate.profile.bio && <p class="swipe-card-bio">{candidate.profile.bio}</p>}
                {sharedHtml && <div class="swipe-card-chips">{sharedHtml}</div>}
                <div class="swipe-card-starter">💬 {starter}</div>
              </div>
            </div>
          )}
        </div>

        <div class="empty-state" id="emptyState" style={{ display: empty ? 'flex' : 'none' }}>
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.5}><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"></path></svg>
          <h3>No one new right now</h3>
          <p>You've seen everyone available. Check back later or invite friends!</p>
          <button class="btn btn-primary" id="btnSeed" style={{ marginTop: '16px', width: 'auto' }} onClick={async () => { try { await api.seed(30); window.showToast('Added demo users!'); loadFeed(); } catch { window.showToast('Failed to add users', 'error'); } }}>Add Demo Users</button>
        </div>

        <div class="loading" id="loading" style={{ display: loading ? 'flex' : 'none' }}>
          <div class="loading-spinner"></div>
          <p>Loading...</p>
        </div>

        <div class="swipe-actions" id="swipeActions" style={{ display: candidate && !swiping ? 'flex' : 'none' }}>
          <button class="swipe-btn swipe-btn-left" id="btnLeft" aria-label="Pass (Left arrow)" onClick={() => handleSwipe('left')} disabled={swiping}>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5}><line x1="19" y1="12" x2="5" y2="12"></line><polyline points="12 19 5 12 12 5"></polyline></svg>
          </button>
          <button class="swipe-btn swipe-btn-super" id="btnSuper" aria-label="Super Like (Up arrow)" title="Super Like" onClick={() => handleSwipe('super')} disabled={swiping}>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5}><path d="M12 2v20M17 7l-5 5-5-5"></path></svg>
          </button>
          <button class="swipe-btn swipe-btn-right" id="btnRight" aria-label="Like (Right arrow)" onClick={() => handleSwipe('right')} disabled={swiping}>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5}><line x1="5" y1="12" x2="19" y2="12"></line><polyline points="12 5 19 12 12 19"></polyline></svg>
          </button>
        </div>

        <div class="keyboard-hint" id="keyboardHint">← Pass · → Like · ↑ Super Like</div>
      </div>

      <div class="super-like-tooltip" id="superLikeTooltip" role="tooltip">Super Like — they'll see you first</div>
    </div>
  )
}