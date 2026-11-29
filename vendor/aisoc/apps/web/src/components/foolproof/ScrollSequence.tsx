'use client';

/**
 * ScrollSequence: a slim rail on the right edge that climbs "Sequence 9 -> 0" as the page is read.
 * Ten pips, one per Sequence; the lit one follows scroll progress and the last, Sequence 0, is The Fool.
 *
 * Page scroll is on the window (see AppShell), so this listens there. It stays hidden on pages that
 * barely scroll, on narrow screens (CSS), and is invisible to assistive tech: it is pure ornament.
 */

import { useEffect, useRef, useState } from 'react';

const PIPS = Array.from({ length: 10 }, (_, i) => 9 - i);
const NAMES: Record<number, string> = { 9: 'Seer', 8: 'Clown', 7: 'Magician', 6: 'Faceless', 5: 'Marionettist', 4: 'Bizarro', 3: 'Scholar', 2: 'Miracle', 1: 'Attendant', 0: 'The Fool' };

export function ScrollSequence() {
  const [progress, setProgress] = useState(0);
  const [visible, setVisible] = useState(false);
  const raf = useRef(0);

  useEffect(() => {
    const read = () => {
      raf.current = 0;
      const doc = document.documentElement;
      const scrollable = doc.scrollHeight - window.innerHeight;
      setVisible(scrollable > window.innerHeight * 0.15);
      setProgress(scrollable > 0 ? Math.min(1, Math.max(0, window.scrollY / scrollable)) : 0);
    };
    const schedule = () => {
      if (!raf.current) raf.current = requestAnimationFrame(read);
    };
    read();
    window.addEventListener('scroll', schedule, { passive: true });
    window.addEventListener('resize', schedule, { passive: true });
    // Pages load their rows asynchronously, so the document height changes after mount.
    const ro = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(schedule) : null;
    ro?.observe(document.body);
    return () => {
      window.removeEventListener('scroll', schedule);
      window.removeEventListener('resize', schedule);
      ro?.disconnect();
      if (raf.current) cancelAnimationFrame(raf.current);
    };
  }, []);

  const active = Math.min(PIPS.length - 1, Math.floor(progress * PIPS.length));

  return (
    <div className="fp-rail" data-visible={visible} aria-hidden="true" data-testid="fp-rail">
      {PIPS.map((seq, i) => (
        <div key={seq} className="fp-pip" data-active={i === active} data-passed={i < active}>
          <span>{seq === 0 ? 'Sequence 0 · ' : `Sequence ${seq} · `}{NAMES[seq]}</span>
          <i />
        </div>
      ))}
    </div>
  );
}

export default ScrollSequence;
