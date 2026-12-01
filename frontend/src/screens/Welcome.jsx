import { h } from 'preact'
import { useEffect } from 'preact/hooks'
import { setScreen, markScreenReady } from '../app.jsx'
import { Logo } from '../components/Logo.jsx'

export default function Welcome() {
  useEffect(() => {
    markScreenReady()
  }, [])

  return (
    <div class="screen active welcome-screen" id="welcomeScreen">
      <div class="welcome-orb" aria-hidden="true" />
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