'use client';

/**
 * FoolCard3D: "0 · THE FOOL" as a tilting 3D tarot card (CSS 3D, no WebGL, no dependencies).
 *
 * The card art is built from FOUR stacked SVG layers at different translateZ depths, so when the
 * card tilts toward the pointer the figure, the cliff, the gear-sun and the frame separate in
 * parallax: real depth, not a flat picture rotating.
 *
 *   z 0   frame, starfield, title
 *   z 14  crimson moon and the gilded gear-sun
 *   z 26  the cliff edge and the gray fog rolling below it
 *   z 44  the Fool: top hat and feather, coat, bindle on a stick, one foot already over the edge,
 *         and a small dog at his heel
 *
 * Pointer position is written straight to CSS variables (no React render per move). Decorative:
 * aria-hidden (wrap it in a labelled link when it navigates). Reduced motion: no tilt, no float.
 */

import { useRef } from 'react';

const MAX_TILT = 16;

const GOLD = 'url(#fpg)';

export function FoolCard3D({ className = '', size = 'md' }: { className?: string; size?: 'sm' | 'md' }) {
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
    <div
      className={`fp-card-stage ${size === 'sm' ? 'fp-card-sm' : ''} ${className}`}
      aria-hidden="true"
      onPointerMove={onMove}
      onPointerLeave={onLeave}
    >
      <div ref={ref} className="fp-card" data-testid="fp-card">
        {/* One shared defs block; the gradients are referenced by every layer. */}
        <svg width="0" height="0" style={{ position: 'absolute' }} focusable="false">
          <defs>
            <linearGradient id="fpg" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stopColor="#f4e8c6" />
              <stop offset="0.55" stopColor="#d4a94a" />
              <stop offset="1" stopColor="#946a1f" />
            </linearGradient>
            <radialGradient id="fpm" cx="0.5" cy="0.5" r="0.5">
              <stop offset="0" stopColor="#e03a52" stopOpacity="0.95" />
              <stop offset="0.6" stopColor="#b1243a" stopOpacity="0.45" />
              <stop offset="1" stopColor="#b1243a" stopOpacity="0" />
            </radialGradient>
            <linearGradient id="fpf" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stopColor="#9a97a8" stopOpacity="0" />
              <stop offset="1" stopColor="#9a97a8" stopOpacity="0.6" />
            </linearGradient>
            <linearGradient id="fpbg" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stopColor="#1f1830" />
              <stop offset="1" stopColor="#0b0812" />
            </linearGradient>
          </defs>
        </svg>

        {/* z 0: frame, stars, title */}
        <svg className="fp-card-layer" style={{ transform: 'translateZ(0px)' }} viewBox="0 0 190 304" xmlns="http://www.w3.org/2000/svg">
          <rect x="1" y="1" width="188" height="302" rx="13" fill="url(#fpbg)" />
          <rect x="9" y="9" width="172" height="286" rx="8" fill="none" stroke={GOLD} strokeWidth="1.4" />
          <rect x="15" y="15" width="160" height="274" rx="5" fill="none" stroke="#d4a94a" strokeOpacity="0.35" strokeWidth="0.6" />
          {[[34, 60], [52, 40], [150, 52], [162, 86], [28, 112], [168, 134], [40, 150], [154, 176]].map(([x, y], i) => (
            <g key={i} transform={`translate(${x} ${y})`} stroke="#ecd58f" strokeOpacity="0.75" strokeWidth="0.7" strokeLinecap="round">
              <path d="M0 -3v6M-3 0h6" />
            </g>
          ))}
          <text x="95" y="36" textAnchor="middle" fontFamily="Georgia, serif" fontSize="15" letterSpacing="5" fill={GOLD}>0</text>
          <text x="95" y="281" textAnchor="middle" fontFamily="Georgia, serif" fontSize="13" letterSpacing="6" fill={GOLD}>THE FOOL</text>
        </svg>

        {/* z 14: the crimson moon and the gilded gear-sun behind the Fool's head */}
        <svg className="fp-card-layer" style={{ transform: 'translateZ(14px)' }} viewBox="0 0 190 304" xmlns="http://www.w3.org/2000/svg">
          <circle cx="134" cy="92" r="44" fill="url(#fpm)" />
          <g transform="translate(95 112)" stroke={GOLD} fill="none" strokeWidth="1.2" strokeLinecap="round">
            {Array.from({ length: 16 }, (_, i) => (
              <path key={i} d="M0 -46v-7" transform={`rotate(${i * 22.5})`} />
            ))}
            <circle r="45" />
            <circle r="35" strokeOpacity="0.45" strokeDasharray="2 5" />
            <path d="M6 -27a27 27 0 1 0 0 54 21 21 0 0 1 0-54z" fill="#d4a94a" fillOpacity="0.1" strokeOpacity="0.5" />
          </g>
        </svg>

        {/* z 26: the cliff and the gray fog below it */}
        <svg className="fp-card-layer" style={{ transform: 'translateZ(26px)' }} viewBox="0 0 190 304" xmlns="http://www.w3.org/2000/svg">
          <rect x="15" y="206" width="160" height="58" fill="url(#fpf)" />
          <ellipse cx="140" cy="240" rx="38" ry="7" fill="#a8a5b6" fillOpacity="0.22" />
          <ellipse cx="112" cy="254" rx="50" ry="6" fill="#a8a5b6" fillOpacity="0.18" />
          <path d="M15 262 V214 H98 L108 219 L112 232 L106 246 L110 262 Z" fill="#07050b" stroke="#d4a94a" strokeOpacity="0.55" strokeWidth="0.8" />
          {/* rock strata, so the cliff is stone and not a slab */}
          <g fill="none" stroke="#d4a94a" strokeOpacity="0.28" strokeWidth="0.6" strokeLinecap="round">
            <path d="M22 228 H64 M72 228 H92" />
            <path d="M22 240 H44 M52 240 H86 L92 246" />
            <path d="M22 252 H58 M66 252 H100" />
            <path d="M44 218 v10 M64 228 v12 M86 240 v12" strokeOpacity="0.18" />
          </g>
        </svg>

        {/* z 44: the Fool himself, mid-stride at the edge, with his dog */}
        <svg className="fp-card-layer fp-card-fool" style={{ transform: 'translateZ(44px)' }} viewBox="0 0 190 304" xmlns="http://www.w3.org/2000/svg">
          <g fill="#07050b" stroke="#ecd58f" strokeOpacity="0.85" strokeWidth="0.9" strokeLinejoin="round" strokeLinecap="round">
            {/* bindle on a stick, over the shoulder */}
            <path d="M84 150 L52 102" fill="none" strokeWidth="1.3" />
            <path d="M44 94 q8 -7 15 -1 q4 8 -3 14 q-9 3 -12 -4 z" />
            <path d="M47 98 l8 4 M50 93 l5 9" fill="none" strokeOpacity="0.5" strokeWidth="0.6" />
            {/* legs: the back foot planted, the front foot already beyond the edge */}
            <path d="M86 176 L84 212 L92 214 L94 182 Z" />
            <path d="M96 178 L110 198 L120 208 L124 203 L112 188 L106 174 Z" />
            {/* coat */}
            <path d="M80 130 Q94 120 108 130 L114 178 Q96 186 78 180 Z" />
            <path d="M96 128 V182" fill="none" strokeOpacity="0.4" strokeWidth="0.6" />
            {/* pointing arm toward the gear-sun */}
            <path d="M106 134 L124 122 L127 127 L111 142 Z" />
            {/* head, top hat and feather */}
            <circle cx="94" cy="116" r="8.2" />
            <path d="M82 110 H108 L106 106 H84 Z" />
            <path d="M86 106 V89 Q96 85 106 89 V106 Z" />
            <path d="M86 100 H106" fill="none" stroke="#b1243a" strokeOpacity="0.9" strokeWidth="2" />
            <path d="M104 90 Q122 78 130 88 Q118 84 108 94" fill="#b1243a" fillOpacity="0.55" strokeOpacity="0.9" />
            {/* the little dog at his heel */}
            <ellipse cx="62" cy="206" rx="9" ry="4.6" />
            <circle cx="73" cy="201" r="3.8" />
            <path d="M75 197 l3 -4 l1 5" />
            <path d="M54 203 q-6 -6 -3 -11" fill="none" strokeWidth="1.1" />
            <path d="M58 210 v6 M67 210 v6" fill="none" />
          </g>
        </svg>

        <div className="fp-card-glare" />
      </div>
    </div>
  );
}

export default FoolCard3D;
