'use client';

/**
 * FoolCard3D: "0 · THE FOOL" as a tilting, parallaxed 3D tarot card (CSS 3D, no WebGL, no dependencies).
 *
 *   variant "art"     (default) the illustrated card, sliced into depth planes (see FoolArtScene).
 *   variant "vector"  the hand-drawn SVG Fool (FoolCardVector). Also the automatic fallback if any of
 *                     the illustration files fails to load, so the login screen is never left blank.
 *
 * Pointer position is written straight to CSS variables (no React render per move):
 *   --rx/--ry  card tilt          --gx/--gy  glare position       --px/--py  parallax input, -1..1
 * With no pointer the scene sways slowly on its own (CSS), so it is alive on touch screens too.
 * Decorative: aria-hidden (wrap it in a labelled link when it navigates). Under
 * prefers-reduced-motion there is no tilt, float or sway.
 */

import { useRef, useState } from 'react';
import { FoolArtScene } from './FoolArtScene';
import { VectorScene } from './FoolCardVector';

const MAX_TILT = 14;

export interface FoolCard3DProps {
  className?: string;
  size?: 'sm' | 'md';
  variant?: 'art' | 'vector';
}

export function FoolCard3D({ className = '', size = 'md', variant = 'art' }: FoolCard3DProps) {
  const ref = useRef<HTMLDivElement>(null);
  const [artFailed, setArtFailed] = useState(false);
  const useArt = variant === 'art' && !artFailed;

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
    el.style.setProperty('--px', String(Math.max(-1, Math.min(1, (x - 0.5) * 2))));
    el.style.setProperty('--py', String(Math.max(-1, Math.min(1, (y - 0.5) * 2))));
  };
  const onLeave = () => {
    const el = ref.current;
    if (!el) return;
    delete el.dataset.active;
    for (const [k, v] of [['--ry', '0deg'], ['--rx', '0deg'], ['--gx', '50%'], ['--gy', '40%'], ['--px', '0'], ['--py', '0']]) {
      el.style.setProperty(k, v);
    }
  };

  return (
    <div
      className={`fp-card-stage ${size === 'sm' ? 'fp-card-sm' : ''} ${className}`}
      aria-hidden="true"
      onPointerMove={onMove}
      onPointerLeave={onLeave}
    >
      <div ref={ref} className={`fp-card ${useArt ? 'fp-card-art' : ''}`} data-testid="fp-card" data-variant={useArt ? 'art' : 'vector'}>
        {useArt ? <FoolArtScene onError={() => setArtFailed(true)} /> : <VectorScene />}
        <div className="fp-card-glare" />
      </div>
    </div>
  );
}

export default FoolCard3D;
