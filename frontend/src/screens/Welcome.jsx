import { h } from 'preact'
import { useEffect, useRef, useState } from 'preact/hooks'
import { setScreen, markScreenReady } from '../app.jsx'
import { Logo } from '../components/Logo.jsx'

export default function Welcome() {
  const [orbPos, setOrbPos] = useState({ x: 50, y: 40 })
  const [targetPos, setTargetPos] = useState({ x: 50, y: 40 })
  const rafRef = useRef(null)
  const isTouchRef = useRef(false)
  const reducedMotionRef = useRef(false)

  useEffect(() => {
    markScreenReady()
    reducedMotionRef.current = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    if (reducedMotionRef.current) return

    const lerp = (current, target, factor) => current + (target - current) * factor

    const animate = () => {
      setOrbPos(prev => ({
        x: lerp(prev.x, targetPos.x, 0.08),
        y: lerp(prev.y, targetPos.y, 0.08),
      }))
      rafRef.current = requestAnimationFrame(animate)
    }

    const handleMove = (e) => {
      if (isTouchRef.current) return
      const rect = document.documentElement.getBoundingClientRect()
      const centerX = rect.width / 2
      const centerY = rect.height / 2
      const maxOffsetX = rect.width * 0.12
      const maxOffsetY = rect.height * 0.12
      const dx = Math.max(-maxOffsetX, Math.min(maxOffsetX, e.clientX - centerX))
      const dy = Math.max(-maxOffsetY, Math.min(maxOffsetY, e.clientY - centerY))
      const pctX = 50 + (dx / maxOffsetX) * 12
      const pctY = 50 + (dy / maxOffsetY) * 12
      setTargetPos({ x: pctX, y: pctY })
    }

    const handleTouchStart = (e) => {
      isTouchRef.current = true
      const touch = e.touches[0]
      handleMove({ clientX: touch.clientX, clientY: touch.clientY })
    }

    const handleTouchMove = (e) => {
      const touch = e.touches[0]
      handleMove({ clientX: touch.clientX, clientY: touch.clientY })
    }

    const handleTouchEnd = () => {
      isTouchRef.current = false
      setTargetPos({ x: 50, y: 40 })
    }

    document.addEventListener('mousemove', handleMove, { passive: true })
    document.addEventListener('touchstart', handleTouchStart, { passive: true })
    document.addEventListener('touchmove', handleTouchMove, { passive: true })
    document.addEventListener('touchend', handleTouchEnd, { passive: true })

    rafRef.current = requestAnimationFrame(animate)

    return () => {
      document.removeEventListener('mousemove', handleMove)
      document.removeEventListener('touchstart', handleTouchStart)
      document.removeEventListener('touchmove', handleTouchMove)
      document.removeEventListener('touchend', handleTouchEnd)
      if (rafRef.current) cancelAnimationFrame(rafRef.current)
    }
  }, [])

  useEffect(() => {
    if (!reducedMotionRef.current) {
      document.documentElement.style.setProperty('--orb-x', `${orbPos.x}%`)
      document.documentElement.style.setProperty('--orb-y', `${orbPos.y}%`)
    }
  }, [orbPos])

  return (
    <div class="screen active welcome-screen" id="welcomeScreen">
      <div
        class="welcome-orb"
        aria-hidden="true"
        style={{
          '--orb-x': `${orbPos.x}%`,
          '--orb-y': `${orbPos.y}%`,
        }}
      />
      <div class="welcome-content entrance-stagger">
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '12px', marginBottom: 'var(--space-6)' }}>
          <Logo size={44} />
          <span style={{ fontSize: 'var(--text-3xl)', fontWeight: 600, letterSpacing: '-0.02em' }}>frequency</span>
        </div>
        <h1 class="auth-title" style={{ textWrap: 'balance' }}>Find people who get you.</h1>
        <p class="auth-subtitle">Match on taste, connect on depth.</p>
        <div class="auth-form">
          <button type="button" class="btn btn-primary btn-block btn-lg" id="btnQuickStart" onClick={() => setScreen('quickStart')}>Get Started</button>
          <p class="auth-link" style={{ marginTop: 'var(--space-4)', textAlign: 'center' }}>
            <a href="#" onClick={(e) => { e.preventDefault(); setScreen('deviceSecret'); }} style={{ color: 'rgba(255,255,255,0.6)', textDecoration: 'none' }} onMouseOver={(e) => e.target.style.textDecoration = 'underline'} onMouseOut={(e) => e.target.style.textDecoration = 'none'}>I already have a device secret</a>
          </p>
        </div>
        <p class="auth-footer" style={{ marginTop: 'var(--space-8)' }}>By continuing, you agree to our <a href="#" style={{ color: 'var(--color-accent)', fontWeight: 500 }}>Terms</a> and <a href="#" style={{ color: 'var(--color-accent)', fontWeight: 500 }}>Privacy Policy</a>.</p>
      </div>
    </div>
  )
}