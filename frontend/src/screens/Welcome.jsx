import { h } from 'preact'
import { useEffect, useRef, useState } from 'preact/hooks'
import { setScreen, markScreenReady } from '../app.jsx'
import { Logo } from '../components/Logo.jsx'

export default function Welcome() {
  const [orbPos, setOrbPos] = useState({ x: 30, y: 20, x2: 70, y2: 80 })
  const [targetPos, setTargetPos] = useState({ x: 30, y: 20, x2: 70, y2: 80 })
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
        x2: lerp(prev.x2, targetPos.x2, 0.08),
        y2: lerp(prev.y2, targetPos.y2, 0.08),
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
      setTargetPos({
        x: Math.max(18, Math.min(42, pctX - 20)),
        y: Math.max(10, Math.min(30, pctY - 10)),
        x2: Math.max(58, Math.min(82, pctX + 20)),
        y2: Math.max(70, Math.min(90, pctY + 10)),
      })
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
      setTargetPos({ x: 30, y: 20, x2: 70, y2: 80 })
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
      document.documentElement.style.setProperty('--orb2-x', `${orbPos.x2}%`)
      document.documentElement.style.setProperty('--orb2-y', `${orbPos.y2}%`)
    }
  }, [orbPos])

  return (
    <div class="screen active auth-screen welcome-screen" id="welcomeScreen">
      <div
        class="welcome-orb"
        aria-hidden="true"
        style={{
          '--orb-x': `${orbPos.x}%`,
          '--orb-y': `${orbPos.y}%`,
          '--orb2-x': `${orbPos.x2}%`,
          '--orb2-y': `${orbPos.y2}%`,
        }}
      />
      <div class="entrance-stagger">
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 'var(--space-3)', marginBottom: 'var(--space-4)' }}>
          <Logo size={72} />
          <span style={{ fontSize: 'var(--text-3xl)', fontWeight: 600, letterSpacing: '-0.02em' }}>frequency</span>
        </div>
        <h1 class="auth-title">Find people who get you.</h1>
        <p class="auth-subtitle">Match on taste, connect on depth.</p>
        <div class="auth-form">
          <button type="button" class="btn btn-primary btn-block btn-lg" id="btnQuickStart" onClick={() => setScreen('quickStart')}>Get Started</button>
          <div class="auth-divider">or</div>
          <button type="button" class="btn btn-outline btn-block btn-lg" id="btnDeviceSecret" onClick={() => setScreen('deviceSecret')}>Sign in with Device Secret</button>
        </div>
        <p class="auth-footer">By continuing, you agree to our <a href="#">Terms</a> and <a href="#">Privacy Policy</a>.</p>
      </div>
    </div>
  )
}