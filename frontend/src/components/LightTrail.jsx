import { h } from 'preact'
import { useEffect, useRef } from 'preact/hooks'

export function LightTrail() {
  const canvasRef = useRef(null)
  const pointsRef = useRef([])
  const rafRef = useRef(null)
  const animatingRef = useRef(false)
  const dprRef = useRef(1)
  const reducedMotionRef = useRef(false)
  const lastPointRef = useRef(null)
  const targetXRef = useRef(null)
  const targetYRef = useRef(null)

  const stopAnimation = () => {
    if (rafRef.current) {
      cancelAnimationFrame(rafRef.current)
      rafRef.current = null
    }
    animatingRef.current = false
    const canvas = canvasRef.current
    if (canvas) {
      canvas.dataset.active = 'false'
    }
  }

  const startAnimation = () => {
    if (animatingRef.current) return
    animatingRef.current = true
    const canvas = canvasRef.current
    if (canvas) {
      canvas.dataset.active = 'true'
    }
    animate()
  }

  const animate = () => {
    const canvas = canvasRef.current
    if (!canvas || !animatingRef.current) {
      stopAnimation()
      return
    }

    const ctx = canvas.getContext('2d')
    const now = performance.now()
    const dpr = dprRef.current
    const width = canvas.width
    const height = canvas.height

    // Remove points older than 700ms
    pointsRef.current = pointsRef.current.filter(p => now - p.t < 700)

    // Limit to 40 points
    if (pointsRef.current.length > 40) {
      pointsRef.current = pointsRef.current.slice(-40)
    }

    // If no points left, stop animation
    if (pointsRef.current.length === 0) {
      stopAnimation()
      return
    }

    ctx.clearRect(0, 0, width, height)

    // Smooth the points with Catmull-Rom spline for smoother trail
    const smoothedPoints = smoothPoints(pointsRef.current)

    // Draw the glow trail as soft orbs
    for (let i = 1; i < smoothedPoints.length; i++) {
      const p0 = smoothedPoints[i - 1]
      const p1 = smoothedPoints[i]

      const age0 = now - p0.t
      const age1 = now - p1.t
      const alpha0 = Math.max(0, 1 - age0 / 700)
      const alpha1 = Math.max(0, 1 - age1 / 700)

      if (alpha0 === 0 && alpha1 === 0) continue

      // Progress along trail (0 = tail, 1 = head)
      const progress = i / (smoothedPoints.length - 1)

      // Orb size: larger at head, smaller at tail (softer - smaller base, thinner trail)
      const baseSize = 14 * dpr
      const size0 = baseSize * (0.2 + 0.8 * progress) * alpha0
      const size1 = baseSize * (0.2 + 0.8 * progress) * alpha1

      // Color: baby pink at head to lavender at tail - lower saturation
      const r = Math.round(246 * progress + 201 * (1 - progress))
      const g = Math.round(166 * progress + 167 * (1 - progress))
      const b = Math.round(193 * progress + 255 * (1 - progress))

      // Draw soft glow orb with gradient - softer alpha
      const grad = ctx.createRadialGradient(
        p1.x * dpr, p1.y * dpr, 0,
        p1.x * dpr, p1.y * dpr, size1
      )
      grad.addColorStop(0, `rgba(${r}, ${g}, ${b}, ${alpha1 * 0.6})`)
      grad.addColorStop(0.5, `rgba(${r}, ${g}, ${b}, ${alpha1 * 0.25})`)
      grad.addColorStop(1, `rgba(${r}, ${g}, ${b}, 0)`)

      ctx.beginPath()
      ctx.arc(p1.x * dpr, p1.y * dpr, size1, 0, Math.PI * 2)
      ctx.fillStyle = grad
      ctx.globalCompositeOperation = 'lighter'
      ctx.fill()
      ctx.globalCompositeOperation = 'source-over'
    }

    // Draw bright head orb - smaller radius (5px at 1x), softer
    const head = smoothedPoints[smoothedPoints.length - 1]
    const headAge = now - head.t
    const headAlpha = Math.max(0, 1 - headAge / 700)
    if (headAlpha > 0) {
      const headSize = 5 * dpr * headAlpha
      const grad = ctx.createRadialGradient(
        head.x * dpr, head.y * dpr, 0,
        head.x * dpr, head.y * dpr, headSize
      )
      grad.addColorStop(0, `rgba(246, 166, 193, ${headAlpha * 0.7})`)
      grad.addColorStop(0.3, `rgba(246, 166, 193, ${headAlpha * 0.35})`)
      grad.addColorStop(1, `rgba(246, 166, 193, 0)`)

      ctx.beginPath()
      ctx.arc(head.x * dpr, head.y * dpr, headSize, 0, Math.PI * 2)
      ctx.fillStyle = grad
      ctx.globalCompositeOperation = 'lighter'
      ctx.fill()
      ctx.globalCompositeOperation = 'source-over'
    }

    rafRef.current = requestAnimationFrame(animate)
  }

  // Catmull-Rom spline for smooth interpolation
  const smoothPoints = (points) => {
    if (points.length < 3) return points
    const result = []
    for (let i = 0; i < points.length - 1; i++) {
      const p0 = points[Math.max(0, i - 1)]
      const p1 = points[i]
      const p2 = points[i + 1]
      const p3 = points[Math.min(points.length - 1, i + 2)]

      // Add p1
      result.push(p1)

      // Add interpolated point between p1 and p2
      const t = 0.5
      const t2 = t * t
      const t3 = t2 * t

      const x = 0.5 * (
        (2 * p1.x) +
        (-p0.x + p2.x) * t +
        (2 * p0.x - 5 * p1.x + 4 * p2.x - p3.x) * t2 +
        (-p0.x + 3 * p1.x - 3 * p2.x + p3.x) * t3
      )
      const y = 0.5 * (
        (2 * p1.y) +
        (-p0.y + p2.y) * t +
        (2 * p0.y - 5 * p1.y + 4 * p2.y - p3.y) * t2 +
        (-p0.y + 3 * p1.y - 3 * p2.y + p3.y) * t3
      )
      const time = p1.t + (p2.t - p1.t) * t
      result.push({ x, y, t: time })
    }
    result.push(points[points.length - 1])
    return result
  }

  const handlePointerMove = (e) => {
    if (reducedMotionRef.current) return
    const canvas = canvasRef.current
    if (!canvas) return

    // Use getBoundingClientRect fallback for coordinate mapping
    const rect = canvas.getBoundingClientRect()
    const x = (e.clientX - rect.left) * dprRef.current
    const y = (e.clientY - rect.top) * dprRef.current
    const now = performance.now()

    // Store target for interpolation
    targetXRef.current = x
    targetYRef.current = y

    // Add point immediately for responsiveness
    pointsRef.current.push({ x, y, t: now })

    // Limit points
    if (pointsRef.current.length > 40) {
      pointsRef.current = pointsRef.current.slice(-40)
    }

    lastPointRef.current = { x, y, t: now }
    startAnimation()
  }

  const handlePointerLeave = () => {
    // Let it fade out naturally
  }

  const handleTouchMove = (e) => {
    if (reducedMotionRef.current) return
    if (e.touches.length > 0) {
      handlePointerMove({
        clientX: e.touches[0].clientX,
        clientY: e.touches[0].clientY
      })
    }
  }

  const handleResize = () => {
    const canvas = canvasRef.current
    if (!canvas) return
    dprRef.current = Math.min(window.devicePixelRatio || 1, 2)
    const cssWidth = document.documentElement.clientWidth
    const cssHeight = document.documentElement.clientHeight
    canvas.width = cssWidth * dprRef.current
    canvas.height = cssHeight * dprRef.current
    canvas.style.width = cssWidth + 'px'
    canvas.style.height = cssHeight + 'px'
  }

  useEffect(() => {
    reducedMotionRef.current = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    if (reducedMotionRef.current) return

    const canvas = canvasRef.current
    if (!canvas) return

    handleResize()

    window.addEventListener('pointermove', handlePointerMove, { passive: true })
    window.addEventListener('pointerleave', handlePointerLeave, { passive: true })
    window.addEventListener('touchmove', handleTouchMove, { passive: true })
    window.addEventListener('touchend', handlePointerLeave, { passive: true })
    window.addEventListener('resize', handleResize, { passive: true })
    window.addEventListener('orientationchange', handleResize, { passive: true })

    return () => {
      window.removeEventListener('pointermove', handlePointerMove)
      window.removeEventListener('pointerleave', handlePointerLeave)
      window.removeEventListener('touchmove', handleTouchMove)
      window.removeEventListener('touchend', handlePointerLeave)
      window.removeEventListener('resize', handleResize)
      window.removeEventListener('orientationchange', handleResize)
      stopAnimation()
    }
  }, [])

  return (
    <canvas
      ref={canvasRef}
      class="light-trail"
      data-active="false"
      aria-hidden="true"
      style={{
        position: 'fixed',
        inset: 0,
        pointerEvents: 'none',
        zIndex: 9999, // Mount at document.body level via portal
        width: '100vw',
        height: '100vh',
      }}
    />
  )
}