import { h } from 'preact'
import { useState, useEffect, useRef, useCallback } from 'preact/hooks'
import { setScreen, markScreenReady, user } from '../app.jsx'
import { api } from '../api.js'
import { Logo } from '../components/Logo.jsx'

export default function Swipe() {
  const [candidate, setCandidate] = useState(null)
  const [loading, setLoading] = useState(false)
  const [empty, setEmpty] = useState(false)
  const [swiping, setSwiping] = useState(false)
  const [matchCelebration, setMatchCelebration] = useState(null)
  const cardRef = useRef(null)

  // Pointer-based drag state (refs for rAF access)
  const dragRef = useRef({
    isDragging: false,
    startX: 0,
    currentX: 0,
    startTime: 0,
    pointerId: null,
  })
  const rafRef = useRef(null)
  const dragAnimatingRef = useRef(false)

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
        // Show match celebration overlay
        const otherUser = result.match?.other_user
        const score = result.match?.profile?.simulation_score ?? result.match?.profile?.taste_score ?? 0
        setMatchCelebration({
          name: otherUser?.first_name || 'Someone',
          initials: otherUser?.first_name?.charAt(0).toUpperCase() || '?',
          score: Math.round(score),
        })
        // Auto-dismiss after 3 seconds and navigate to matches
        setTimeout(() => {
          setMatchCelebration(null)
          setScreen('matches')
        }, 3000)
      } else {
        loadFeed()
      }
    } catch (err) {
      window.showToast(err.message, 'error')
    } finally {
      setSwiping(false)
    }
  }, [candidate, swiping])

  // rAF animation loop for smooth drag
  const animateDrag = useCallback(() => {
    const d = dragRef.current
    if (!d.isDragging || !cardRef.current) {
      dragAnimatingRef.current = false
      return
    }

    const maxSwipe = window.innerWidth * 0.4
    const clampedX = Math.max(-maxSwipe, Math.min(maxSwipe, d.currentX))
    const rotation = clampedX / maxSwipe * 25

    // Use translate3d for GPU acceleration
    cardRef.current.style.transform = `translate3d(${clampedX}px, 0, 0) rotate(${rotation}deg)`
    cardRef.current.style.willChange = 'transform'

    if (Math.abs(clampedX) > 60) {
      cardRef.current.style.boxShadow = clampedX > 0
        ? '0 12px 40px rgba(16, 185, 129, 0.3)'
        : '0 12px 40px rgba(239, 68, 68, 0.3)'
    } else {
      cardRef.current.style.boxShadow = ''
    }

    dragAnimatingRef.current = true
    rafRef.current = requestAnimationFrame(animateDrag)
  }, [])

  const startDrag = useCallback((clientX, pointerId) => {
    if (swiping || dragRef.current.isDragging) return
    dragRef.current = {
      isDragging: true,
      startX: clientX,
      currentX: 0,
      startTime: performance.now(),
      pointerId,
    }
    if (cardRef.current) {
      cardRef.current.style.transition = 'none'
      cardRef.current.style.willChange = 'transform'
    }
    if (!dragAnimatingRef.current) {
      animateDrag()
    }
  }, [swiping, animateDrag])

  const moveDrag = useCallback((clientX) => {
    const d = dragRef.current
    if (!d.isDragging || swiping) return
    d.currentX = clientX - d.startX
  }, [swiping])

  const endDrag = useCallback(() => {
    const d = dragRef.current
    if (!d.isDragging || swiping) return

    const { currentX, startTime } = d
    d.isDragging = false
    d.pointerId = null

    const card = cardRef.current
    if (card) {
      card.style.willChange = 'auto'
    }

    const threshold = window.innerWidth * 0.25
    const velocity = Math.abs(currentX) / (performance.now() - startTime)
    const shouldSwipe = Math.abs(currentX) > threshold || velocity > 0.5

    if (shouldSwipe && Math.abs(currentX) > 60) {
      const direction = currentX > 0 ? 'right' : 'left'
      if (card) {
        // Fly off with velocity-based animation
        const flyX = direction === 'right' ? window.innerWidth * 1.5 : -window.innerWidth * 1.5
        const flyRotation = direction === 'right' ? 45 : -45
        card.style.transition = 'transform 320ms cubic-bezier(0.22, 0.9, 0.3, 1)'
        card.style.transform = `translate3d(${flyX}px, 0, 0) rotate(${flyRotation}deg)`
        setTimeout(() => handleSwipe(direction), 320)
      } else {
        handleSwipe(direction)
      }
    } else {
      // Spring back
      if (card) {
        card.style.transition = 'transform 320ms cubic-bezier(0.22, 0.9, 0.3, 1)'
        card.style.transform = ''
        card.style.boxShadow = ''
      }
    }
  }, [swiping, handleSwipe])

  // Pointer events (handles both mouse and touch)
  useEffect(() => {
    const handlePointerDown = (e) => {
      if (e.target.closest('.swipe-actions') || e.target.closest('button')) return
      if (swiping) return
      startDrag(e.clientX, e.pointerId)
      if (cardRef.current) {
        cardRef.current.setPointerCapture(e.pointerId)
      }
    }

    const handlePointerMove = (e) => {
      moveDrag(e.clientX)
    }

    const handlePointerUp = (e) => {
      if (dragRef.current.pointerId !== e.pointerId) return
      if (cardRef.current && dragRef.current.pointerId !== null) {
        try {
          cardRef.current.releasePointerCapture(e.pointerId)
        } catch (_) {}
      }
      endDrag()
    }

    const handlePointerCancel = (e) => {
      if (dragRef.current.pointerId !== e.pointerId) return
      if (cardRef.current && dragRef.current.pointerId !== null) {
        try {
          cardRef.current.releasePointerCapture(e.pointerId)
        } catch (_) {}
      }
      endDrag()
    }

    const handlePointerLeave = (e) => {
      // Don't end drag on leave - pointer capture keeps it going
    }

    document.addEventListener('pointerdown', handlePointerDown)
    document.addEventListener('pointermove', handlePointerMove)
    document.addEventListener('pointerup', handlePointerUp)
    document.addEventListener('pointercancel', handlePointerCancel)
    document.addEventListener('pointerleave', handlePointerLeave)

    return () => {
      document.removeEventListener('pointerdown', handlePointerDown)
      document.removeEventListener('pointermove', handlePointerMove)
      document.removeEventListener('pointerup', handlePointerUp)
      document.removeEventListener('pointercancel', handlePointerCancel)
      document.removeEventListener('pointerleave', handlePointerLeave)
      if (rafRef.current) {
        cancelAnimationFrame(rafRef.current)
      }
    }
  }, [swiping, startDrag, moveDrag, endDrag])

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
  }, [swiping, handleSwipe])

  const sharedHtml = candidate?.profile ? (
    (candidate.profile.music?.items?.slice(0, 3) || [])
      .concat(candidate.profile.movies?.items?.slice(0, 2) || [])
      .concat(candidate.profile.games?.items?.slice(0, 2) || [])
      .concat(candidate.profile.books?.items?.slice(0, 2) || [])
      .filter(Boolean)
      .slice(0, 6)
      .map(item => <span class="chip chip-primary" key={item}>{item}</span>)
  ) : null

  // Check if this candidate was super liked (from feed API)
  const isSuperLiked = candidate?.super_like === true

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
        <div id="cardContainer" style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center' }}>
          {candidate && (
            <div
              ref={cardRef}
              class="swipe-card card"
              id="swipeCard"
              role="button"
              tabIndex={0}
              aria-label={`${candidate.user.first_name}, ${candidate.user.age}, ${Math.round(score)}% match`}
              draggable="false"
              style={{ width: '100%', maxWidth: '100%' }}
            >
              <div class="swipe-card-image" style={{
                background: 'linear-gradient(135deg, var(--color-accent-soft) 0%, var(--color-bg-muted) 100%)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                color: 'var(--color-accent)',
                fontSize: '64px',
                fontWeight: 700,
                aspectRatio: '1 / 1.2',
                borderRadius: 'var(--radius-xl) var(--radius-xl) 0 0',
              }}>{initials}</div>
              <div class="swipe-card-content card-body">
                <div class="swipe-card-header" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 'var(--space-3)' }}>
                  <div>
                    <h2 class="swipe-card-name" style={{ fontSize: 'var(--text-2xl)', fontWeight: 700, color: 'var(--color-text)', margin: 0 }}>
                      {candidate.user.first_name}
                      {isSuperLiked && (
                        <span style={{
                          display: 'inline-flex',
                          alignItems: 'center',
                          marginLeft: 'var(--space-2)',
                          color: '#F6A6C1',
                          filter: 'drop-shadow(0 0 6px rgba(246,166,193,0.6))',
                        }}>
                          <svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor">
                            <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/>
                          </svg>
                        </span>
                      )}
                      <span class="swipe-card-age" style={{ fontSize: 'var(--text-xl)', fontWeight: 400, color: 'var(--color-text-muted)', marginLeft: 'var(--space-2)' }}>{candidate.user.age}</span>
                    </h2>
                    <div style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)', marginTop: '4px' }}>{candidate.user.city} · {candidate.user.gender}</div>
                  </div>
                  <span class="badge badge-match" style={{ fontSize: 'var(--text-sm)', fontWeight: 600 }}>{Math.round(score)}% match</span>
                </div>
                {candidate.profile.bio && <p class="swipe-card-bio" style={{ color: 'var(--color-text)', lineHeight: 'var(--leading-relaxed)', marginBottom: 'var(--space-4)' }}>{candidate.profile.bio}</p>}
                {sharedHtml && <div class="swipe-card-chips" style={{ display: 'flex', flexWrap: 'wrap', gap: 'var(--space-2)', marginBottom: 'var(--space-4)' }}>{sharedHtml}</div>}
                <div class="swipe-card-starter" style={{ fontSize: 'var(--text-sm)', color: 'var(--color-text-muted)', fontStyle: 'italic', padding: 'var(--space-3)', background: 'var(--color-bg-muted)', borderRadius: 'var(--radius-md)', border: '1px solid var(--color-border)' }}>💬 {starter}</div>
              </div>
            </div>
          )}
        </div>

        <div class="empty-state" id="emptyState" style={{ display: empty ? 'flex' : 'none', flex: 1 }}>
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={1.5} style={{ width: 64, height: 64, color: 'var(--color-text-subtle)' }}><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"></path></svg>
          <h3>No one new right now</h3>
          <p style={{ color: 'var(--color-text-muted)' }}>You've seen everyone available. Check back later or invite friends!</p>
          <button class="btn btn-primary" id="btnSeed" style={{ marginTop: 'var(--space-4)', width: 'auto' }} onClick={async () => { try { await api.seed(30); window.showToast('Added demo users!'); loadFeed(); } catch { window.showToast('Failed to add users', 'error'); } }}>Add Demo Users</button>
        </div>

        <div class="loading" id="loading" style={{ display: loading ? 'flex' : 'none', flex: 1, flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 'var(--space-3)' }}>
          <div class="loading-spinner"></div>
          <p>Loading...</p>
        </div>
      </div>

      <div class="swipe-actions" id="swipeActions" style={{
        display: candidate && !swiping ? 'flex' : 'none',
        position: 'fixed',
        bottom: 'calc(var(--tab-bar-height) + var(--safe-bottom) + var(--space-4))',
        left: '50%',
        transform: 'translateX(-50%)',
        gap: 'var(--space-3)',
        zIndex: 50,
        maxWidth: 'var(--max-content-width)',
        padding: '0 var(--space-4)',
        width: '100%',
        boxSizing: 'border-box',
        justifyContent: 'center',
      }}>
        <button class="swipe-btn swipe-btn-left btn btn-secondary btn-lg" id="btnLeft" aria-label="Pass (Left arrow)" onClick={() => handleSwipe('left')} disabled={swiping} style={{ width: '60px', height: '60px', padding: 0, borderRadius: 'var(--radius-full)', minHeight: '60px', minWidth: '60px' }}>
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5} style={{ width: '24px', height: '24px' }}><line x1="19" y1="12" x2="5" y2="12"></line><polyline points="12 19 5 12 12 5"></polyline></svg>
        </button>
        <button class="swipe-btn swipe-btn-super btn btn-primary btn-lg" id="btnSuper" aria-label="Super Like (Up arrow)" title="Super Like" onClick={() => handleSwipe('super')} disabled={swiping} style={{ width: '72px', height: '72px', padding: 0, borderRadius: 'var(--radius-full)', minHeight: '72px', minWidth: '72px', boxShadow: 'var(--shadow-lg)' }}>
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5} style={{ width: '28px', height: '28px' }}><path d="M12 2v20M17 7l-5 5-5-5"></path></svg>
        </button>
        <button class="swipe-btn swipe-btn-right btn btn-primary btn-lg" id="btnRight" aria-label="Like (Right arrow)" onClick={() => handleSwipe('right')} disabled={swiping} style={{ width: '60px', height: '60px', padding: 0, borderRadius: 'var(--radius-full)', minHeight: '60px', minWidth: '60px' }}>
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5} style={{ width: '24px', height: '24px' }}><line x1="5" y1="12" x2="19" y2="12"></line><polyline points="12 5 19 12 12 19"></polyline></svg>
        </button>
      </div>

      <div class="keyboard-hint" id="keyboardHint" style={{
        position: 'fixed',
        bottom: 'calc(var(--tab-bar-height) + var(--safe-bottom) + 140px)',
        left: '50%',
        transform: 'translateX(-50%)',
        fontSize: 'var(--text-xs)',
        color: 'var(--color-text-subtle)',
        whiteSpace: 'nowrap',
        zIndex: 40,
      }}>← Pass · → Like · ↑ Super Like</div>

      <div class="super-like-tooltip" id="superLikeTooltip" role="tooltip" style={{
        position: 'fixed',
        bottom: 'calc(var(--tab-bar-height) + var(--safe-bottom) + 200px)',
        left: '50%',
        transform: 'translateX(-50%)',
        fontSize: 'var(--text-xs)',
        color: 'var(--color-accent)',
        background: 'var(--color-accent-soft)',
        padding: 'var(--space-1) var(--space-3)',
        borderRadius: 'var(--radius-full)',
        border: '1px solid var(--color-accent)',
        whiteSpace: 'nowrap',
        zIndex: 40,
        opacity: 0,
        pointerEvents: 'none',
        transition: 'opacity 0.2s ease-out',
      }}>Super Like — they'll see you first</div>

      {/* IT'S A MATCH Celebration Overlay */}
      {matchCelebration && (
        <div
          class="match-celebration"
          id="matchCelebration"
          role="dialog"
          aria-modal="true"
          aria-labelledby="matchCelebrationTitle"
          style={{
            position: 'fixed',
            inset: 0,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 200,
            background: 'rgba(0, 0, 0, 0.6)',
            backdropFilter: 'blur(8px)',
            WebkitBackdropFilter: 'blur(8px)',
            animation: 'fadeIn 0.3s ease-out',
          }}
        >
          <div
            class="glass-card-strong"
            style={{
              textAlign: 'center',
              padding: 'var(--space-10) var(--space-8)',
              maxWidth: '320px',
              width: '90%',
              animation: 'scaleIn 0.4s cubic-bezier(0.34, 1.56, 0.64, 1)',
              position: 'relative',
              overflow: 'hidden',
            }}
          >
            {/* Pink pulse ring animation */}
            <div
              class="match-pulse-ring"
              style={{
                position: 'absolute',
                top: '50%',
                left: '50%',
                transform: 'translate(-50%, -50%)',
                width: '280px',
                height: '280px',
                borderRadius: '50%',
                border: '3px solid #F6A6C1',
                opacity: 0,
                animation: 'pulseRing 2s ease-out infinite',
                pointerEvents: 'none',
              }}
            />
            <div
              class="match-pulse-ring"
              style={{
                position: 'absolute',
                top: '50%',
                left: '50%',
                transform: 'translate(-50%, -50%)',
                width: '280px',
                height: '280px',
                borderRadius: '50%',
                border: '3px solid #F6A6C1',
                opacity: 0,
                animation: 'pulseRing 2s ease-out infinite 0.5s',
                pointerEvents: 'none',
              }}
            />
            <div
              class="match-pulse-ring"
              style={{
                position: 'absolute',
                top: '50%',
                left: '50%',
                transform: 'translate(-50%, -50%)',
                width: '280px',
                height: '280px',
                borderRadius: '50%',
                border: '3px solid #F6A6C1',
                opacity: 0,
                animation: 'pulseRing 2s ease-out infinite 1s',
                pointerEvents: 'none',
              }}
            />

            {/* Stars */}
            {[1, 2, 3, 4, 5, 6, 7, 8].map((_, i) => (
              <div
                key={i}
                class="match-star"
                style={{
                  position: 'absolute',
                  top: '50%',
                  left: '50%',
                  width: '12px',
                  height: '12px',
                  background: 'linear-gradient(135deg, #F6A6C1, #F5D06A)',
                  clipPath: 'polygon(50% 0%, 61% 35%, 98% 35%, 68% 57%, 79% 91%, 50% 70%, 21% 91%, 32% 57%, 2% 35%, 39% 35%)',
                  transform: `translate(-50%, -50%) rotate(${i * 45}deg) translateY(-130px) rotate(-${i * 45}deg)`,
                  opacity: 0,
                  animation: `starBurst 1.5s ease-out ${0.2 + i * 0.1}s forwards`,
                  pointerEvents: 'none',
                }}
              />
            ))}

            <h2
              id="matchCelebrationTitle"
              style={{
                position: 'relative',
                zIndex: 10,
                fontFamily: 'var(--font-serif)',
                fontSize: 'var(--text-4xl)',
                fontWeight: 700,
                color: '#F6A6C1',
                textShadow: '0 0 30px rgba(246, 166, 193, 0.8), 0 0 60px rgba(246, 166, 193, 0.4)',
                margin: 0,
                letterSpacing: '0.02em',
                animation: 'textGlow 2s ease-in-out infinite alternate',
              }}
            >
              IT&apos;S A MATCH
            </h2>

            <div
              class="match-initials"
              style={{
                position: 'relative',
                zIndex: 10,
                width: '100px',
                height: '100px',
                margin: 'var(--space-6) auto',
                borderRadius: 'var(--radius-full)',
                background: 'linear-gradient(135deg, var(--color-accent-soft) 0%, var(--color-lavender-soft) 100%)',
                border: '3px solid var(--color-border)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontSize: '48px',
                fontWeight: 700,
                color: 'var(--color-accent)',
                boxShadow: 'var(--shadow-lg), 0 0 40px rgba(246, 166, 193, 0.3)',
                animation: 'initialsPop 0.6s cubic-bezier(0.34, 1.56, 0.64, 1) 0.2s both',
              }}
            >
              {matchCelebration.initials}
            </div>

            <div
              class="match-score"
              style={{
                position: 'relative',
                zIndex: 10,
                fontSize: 'var(--text-3xl)',
                fontWeight: 700,
                fontFamily: 'var(--font-mono)',
                color: 'var(--color-success)',
                marginBottom: 'var(--space-2)',
                textShadow: '0 0 20px rgba(16, 185, 129, 0.5)',
              }}
            >
              {matchCelebration.score}% Compatibility
            </div>

            <p
              style={{
                position: 'relative',
                zIndex: 10,
                color: 'var(--color-text-muted)',
                marginBottom: 'var(--space-8)',
                fontSize: 'var(--text-base)',
              }}
            >
              You and {matchCelebration.name} liked each other!
            </p>

            <div style={{ position: 'relative', zIndex: 10, display: 'flex', gap: 'var(--space-3)', justifyContent: 'center', flexWrap: 'wrap' }}>
              <button
                class="btn btn-primary btn-lg"
                onClick={() => {
                  setMatchCelebration(null)
                  setScreen('matches')
                }}
                style={{ minWidth: '140px' }}
              >
                View Matches
              </button>
              <button
                class="btn btn-secondary btn-lg"
                onClick={() => setMatchCelebration(null)}
                style={{ minWidth: '140px' }}
              >
                Keep Swiping
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}