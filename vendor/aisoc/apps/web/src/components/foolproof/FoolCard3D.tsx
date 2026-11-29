'use client';

/**
 * FoolCard3D: "0 · THE FOOL" as a tilting 3D tarot card (CSS 3D, no WebGL, no dependencies).
 *
 * Pointer position drives rotateX/rotateY and a moving glare through CSS variables. The values are
 * written straight to the element so a pointer move never triggers a React render. Decorative:
 * aria-hidden. Under prefers-reduced-motion the float animation and tilt transition are disabled
 * in foolproof.css, and the tilt is skipped here.
 */

import { useRef } from 'react';

const MAX_TILT = 16;

export function FoolCard3D({ className = '' }: { className?: string }) {
  const ref = useRef<HTMLDivElement>(null);

  const reduced = () => typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;

  const onMove = (e: React.PointerEvent<HTMLDivElement>) => {
    const el = ref.current;
    if (!el || reduced()) return;
    const r = el.getBoundingClientRect();
    const x = (e.clientX - r.left) / r.width;
    const y = (e.clientY - r.top) / r.height;
    el.dataset.active = 'true';
    el.style.setProperty('--ry', `${(x - 0.5) * 2 * MAX_TILT}deg`);
    el.style.setProperty('--rx', `${-(y - 0.5) * 2 * MAX_TILT}deg`);
    el.style.setProperty('--gx', `${x * 100}%`);
    el.style.setProperty('--gy', `${y * 100}%`);
  };
  const onLeave = () => {
    const el = ref.current;
    if (!el) return;
    delete el.dataset.active;
    el.style.setProperty('--ry', '0deg');
    el.style.setProperty('--rx', '0deg');
    el.style.setProperty('--gx', '50%');
    el.style.setProperty('--gy', '40%');
  };

  return (
    <div className={`fp-card-stage ${className}`} aria-hidden="true" onPointerMove={onMove} onPointerLeave={onLeave}>
      <div ref={ref} className="fp-card" data-testid="fp-card">
        <svg className="fp-card-art" viewBox="0 0 190 304" xmlns="http://www.w3.org/2000/svg">
          <defs>
            <linearGradient id="fpg" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stopColor="#f4e8c6" />
              <stop offset="0.55" stopColor="#d4a94a" />
              <stop offset="1" stopColor="#946a1f" />
            </linearGradient>
            <radialGradient id="fpm" cx="0.5" cy="0.5" r="0.5">
              <stop offset="0" stopColor="#d6384f" stopOpacity="0.9" />
              <stop offset="1" stopColor="#b1243a" stopOpacity="0" />
            </radialGradient>
            <linearGradient id="fpf" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stopColor="#8a8798" stopOpacity="0" />
              <stop offset="1" stopColor="#8a8798" stopOpacity="0.5" />
            </linearGradient>
          </defs>
          <rect x="1" y="1" width="188" height="302" rx="13" fill="#0e0b15" />
          <rect x="9" y="9" width="172" height="286" rx="8" fill="none" stroke="url(#fpg)" strokeWidth="1.4" />
          <rect x="15" y="15" width="160" height="274" rx="5" fill="none" stroke="#d4a94a" strokeOpacity="0.35" strokeWidth="0.6" />

          <text x="95" y="38" textAnchor="middle" fontFamily="Georgia, serif" fontSize="15" letterSpacing="5" fill="url(#fpg)">0</text>

          {/* crimson moon + gilded cog */}
          <circle cx="132" cy="84" r="46" fill="url(#fpm)" />
          <g transform="translate(95 118)" stroke="url(#fpg)" fill="none" strokeWidth="1.3">
            {Array.from({ length: 16 }, (_, i) => (
              <path key={i} d="M0 -50v-7" transform={`rotate(${i * 22.5})`} strokeLinecap="round" />
            ))}
            <circle r="49" />
            <circle r="38" strokeOpacity="0.5" strokeDasharray="2 5" />
            <path d="M8 -30a30 30 0 1 0 0 60 24 24 0 0 1 0-60z" fill="#d4a94a" fillOpacity="0.14" />
            <circle cx="10" cy="-2" r="4" fill="#ecd58f" stroke="none" />
          </g>

          {/* the cliff edge in the fog, a lone silhouette with a top hat */}
          <rect x="15" y="196" width="160" height="60" fill="url(#fpf)" />
          <path d="M15 262 L15 238 L62 238 L72 226 L120 226 L130 238 L175 238 L175 262 Z" fill="#07050b" stroke="#d4a94a" strokeOpacity="0.4" strokeWidth="0.6" />
          <g className="fp-card-float" fill="#07050b" stroke="#d4a94a" strokeOpacity="0.7" strokeWidth="0.8">
            <rect x="86" y="190" width="18" height="10" rx="1.5" />
            <rect x="80" y="199" width="30" height="3" rx="1" />
            <path d="M85 202h20l3 24H82z" />
          </g>

          <text x="95" y="278" textAnchor="middle" fontFamily="Georgia, serif" fontSize="14" letterSpacing="6" fill="url(#fpg)">THE FOOL</text>
        </svg>
        <div className="fp-card-glare" />
      </div>
    </div>
  );
}

export default FoolCard3D;
