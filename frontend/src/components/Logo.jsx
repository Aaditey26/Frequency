import { h } from 'preact'

export function Logo({ size = 64, className = '' }) {
  return (
    <div className={className} style={{ width: size, height: size }}>
      <svg
        width={size}
        height={size}
        viewBox="0 0 64 64"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
      >
        <defs>
          <linearGradient id="waveCoral" x1="0" y1="32" x2="64" y2="32" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#E86C5E" />
            <stop offset="100%" stopColor="#F07A6C" />
          </linearGradient>
          <linearGradient id="waveViolet" x1="0" y1="32" x2="64" y2="32" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="rgba(255,255,255,0.9)" />
            <stop offset="100%" stopColor="rgba(180,160,255,0.9)" />
          </linearGradient>
        </defs>
        <path
          d="M2 32 C10 20 18 20 22 28 C26 36 34 36 38 32 C42 28 50 28 54 32 C58 36 62 36 62 32"
          stroke="url(#waveCoral)"
          strokeWidth="5.5"
          strokeLinecap="round"
          strokeLinejoin="round"
          fill="none"
          opacity="0.95"
        />
        <path
          d="M2 32 C10 44 18 44 22 36 C26 28 34 28 38 32 C42 36 50 36 54 32 C58 28 62 28 62 32"
          stroke="url(#waveViolet)"
          strokeWidth="5.5"
          strokeLinecap="round"
          strokeLinejoin="round"
          fill="none"
          opacity="0.85"
        />
      </svg>
    </div>
  )
}

export default function LogoComponent({ size = 64, className = '' }) {
  return <Logo size={size} className={className} />
}