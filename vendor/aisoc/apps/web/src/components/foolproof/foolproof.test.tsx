import { act, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { FogBackdrop } from './FogBackdrop';
import { FoolCard3D } from './FoolCard3D';
import { FoolMark } from './FoolMark';
import { ScrollSequence } from './ScrollSequence';

function setViewport(scrollHeight: number, innerHeight: number, scrollY: number) {
  Object.defineProperty(document.documentElement, 'scrollHeight', { configurable: true, value: scrollHeight });
  Object.defineProperty(window, 'innerHeight', { configurable: true, value: innerHeight });
  Object.defineProperty(window, 'scrollY', { configurable: true, value: scrollY });
}

describe('FogBackdrop', () => {
  it('renders an aria-hidden host and survives an environment with no WebGL (CSS fallback stays)', () => {
    // jsdom has no WebGL: getContext returns null/undefined, so the effect must bail quietly.
    const { container } = render(<FogBackdrop />);
    const host = screen.getByTestId('fp-backdrop');
    expect(host).toHaveAttribute('aria-hidden', 'true');
    expect(host.className).toContain('fp-backdrop');
    expect(container.querySelector('canvas')).toBeNull();
  });

  it('unmounts cleanly', () => {
    const { unmount } = render(<FogBackdrop particles={10} />);
    expect(() => unmount()).not.toThrow();
  });
});

describe('FoolCard3D', () => {
  const rect = { left: 0, top: 0, width: 200, height: 320, right: 200, bottom: 320, x: 0, y: 0, toJSON: () => ({}) };

  it('is decorative and tilts toward the pointer through CSS variables', () => {
    window.matchMedia = vi.fn().mockReturnValue({ matches: false }) as unknown as typeof window.matchMedia;
    const { container } = render(<FoolCard3D />);
    expect(container.firstChild).toHaveAttribute('aria-hidden', 'true');
    const card = screen.getByTestId('fp-card');
    card.getBoundingClientRect = () => rect as DOMRect;
    fireEvent.pointerMove(container.firstChild as Element, { clientX: 200, clientY: 0 });
    expect(card.style.getPropertyValue('--ry')).toBe('16deg');     // pointer at the right edge
    expect(card.style.getPropertyValue('--rx')).toBe('16deg');     // pointer at the top edge
    expect(card.dataset.active).toBe('true');
    fireEvent.pointerLeave(container.firstChild as Element);
    expect(card.style.getPropertyValue('--ry')).toBe('0deg');
    expect(card.dataset.active).toBeUndefined();
  });

  it('is built from four depth layers so the tilt produces parallax, with The Fool at the front', () => {
    const { container } = render(<FoolCard3D size="sm" />);
    const layers = Array.from(container.querySelectorAll('.fp-card-layer')) as SVGElement[];
    expect(layers).toHaveLength(4);
    const z = layers.map((l) => Number((l.getAttribute('style') ?? '').match(/translateZ\((\d+)px\)/)?.[1]));
    expect(z).toEqual([...z].sort((a, b) => a - b));            // strictly back-to-front
    expect(z[0]).toBe(0);
    expect(layers[3].classList.contains('fp-card-fool')).toBe(true);
    expect(container.textContent).toContain('THE FOOL');
    expect(container.firstChild).toHaveClass('fp-card-sm');
  });

  it('does not tilt for users who prefer reduced motion', () => {
    window.matchMedia = vi.fn().mockReturnValue({ matches: true }) as unknown as typeof window.matchMedia;
    const { container } = render(<FoolCard3D />);
    const card = screen.getByTestId('fp-card');
    card.getBoundingClientRect = () => rect as DOMRect;
    fireEvent.pointerMove(container.firstChild as Element, { clientX: 200, clientY: 0 });
    expect(card.style.getPropertyValue('--ry')).toBe('');
  });
});

describe('FoolMark', () => {
  it('is hidden from assistive tech unless titled', () => {
    const { container, rerender } = render(<FoolMark />);
    expect(container.querySelector('svg')).toHaveAttribute('aria-hidden', 'true');
    rerender(<FoolMark title="Foolproof" />);
    expect(screen.getByRole('img', { name: 'Foolproof' })).toBeInTheDocument();
  });
});

describe('ScrollSequence', () => {
  beforeEach(() => { vi.useFakeTimers(); vi.stubGlobal('requestAnimationFrame', (cb: FrameRequestCallback) => setTimeout(() => cb(0), 0) as unknown as number); });
  afterEach(() => { vi.useRealTimers(); vi.unstubAllGlobals(); });

  it('stays hidden on a page that barely scrolls', () => {
    setViewport(900, 800, 0);
    render(<ScrollSequence />);
    expect(screen.getByTestId('fp-rail')).toHaveAttribute('data-visible', 'false');
  });

  it('has ten pips, Sequence 9 first and The Fool last, and climbs with scroll', () => {
    setViewport(3000, 1000, 0);
    const { container } = render(<ScrollSequence />);
    const rail = screen.getByTestId('fp-rail');
    expect(rail).toHaveAttribute('aria-hidden', 'true');
    expect(rail).toHaveAttribute('data-visible', 'true');
    const pips = () => Array.from(container.querySelectorAll('.fp-pip'));
    expect(pips()).toHaveLength(10);
    expect(pips()[0].textContent).toContain('Sequence 9');
    expect(pips()[9].textContent).toContain('The Fool');
    expect(pips()[0]).toHaveAttribute('data-active', 'true');

    act(() => { setViewport(3000, 1000, 2000); window.dispatchEvent(new Event('scroll')); vi.runAllTimers(); });
    expect(pips()[9]).toHaveAttribute('data-active', 'true');       // bottom of the page = Sequence 0
    expect(pips()[0]).toHaveAttribute('data-passed', 'true');
  });
});
