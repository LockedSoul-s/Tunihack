/**
 * FoolArtScene: the illustrated Fool as a SHADOW BOX.
 *
 * The card art was sliced into depth planes (back to front):
 *   bg      the neon city, pipes and windows (the figure and dog are inpainted out of this plate)
 *   pipes   the pipe bundle down the right side
 *   figure  the masked wanderer, raised arm and staff
 *   near    the ledge, brick wall, fan and the painted wash at lower left
 *   dog     the dog at his heel
 *   frame   the gold tech frame and painted border, with a window cut out of it
 *
 * The frame stays on the front plane. The scene layers sit in a clipped window behind it and are
 * translated by the pointer in proportion to their depth (`--d`), so a nearer layer moves further:
 * you are looking through a window into depth. On top of that the whole card tilts in CSS 3D and the
 * frame floats forward of the window, which adds a second, true-3D parallax.
 *
 * Layer files live in /public/foolproof. All six are 540x760 and registered to the same grid, so at
 * rest they recompose to the original artwork (mean difference 0.6/255 when measured).
 */

const LAYERS = [
  { key: 'bg', src: '/foolproof/fool-bg.webp', depth: 0.15 },
  { key: 'pipes', src: '/foolproof/fool-pipes.webp', depth: 0.35 },
  { key: 'figure', src: '/foolproof/fool-figure.webp', depth: 0.65 },
  { key: 'near', src: '/foolproof/fool-near.webp', depth: 0.9 },
  { key: 'dog', src: '/foolproof/fool-dog.webp', depth: 1.0 },
] as const;

export const FOOL_ART_LAYER_COUNT = LAYERS.length;

export function FoolArtScene({ onError }: { onError?: () => void }) {
  return (
    <>
      <div className="fp-scene" data-testid="fp-scene">
        {LAYERS.map((l) => (
          // Decorative, local, fixed-size art: next/image adds nothing here.
          // eslint-disable-next-line @next/next/no-img-element
          <img
            key={l.key}
            src={l.src}
            alt=""
            draggable={false}
            decoding="async"
            className="fp-layer"
            data-layer={l.key}
            style={{ '--d': l.depth } as React.CSSProperties}
            onError={onError}
          />
        ))}
      </div>
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        src="/foolproof/fool-frame.webp"
        alt=""
        draggable={false}
        decoding="async"
        className="fp-frame"
        data-layer="frame"
        onError={onError}
      />
    </>
  );
}

export default FoolArtScene;
