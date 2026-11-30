import { h } from 'preact'

export function Logo({ size = 44, className = '' }) {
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
        <path
          d="M2 32 C10 20 18 20 22 28 C26 36 34 36 38 32 C42 28 50 28 54 32 C58 36 62 36 62 32"
          stroke="#F0705F"
          strokeWidth="5.5"
          strokeLinecap="round"
          strokeLinejoin="round"
          fill="none"
          opacity="1"
        />
        <path
          d="M2 32 C10 44 18 44 22 36 C26 28 34 28 38 32 C42 36 50 36 54 32 C58 28 62 28 62 32"
          stroke="#A99BFF"
          strokeWidth="5.5"
          strokeLinecap="round"
          strokeLinejoin="round"
          fill="none"
          opacity="1"
        />
      </svg>
    </div>
  )
}

export default function LogoComponent({ size = 44, className = '' }) {
  return <Logo size={size} className={className} />
}