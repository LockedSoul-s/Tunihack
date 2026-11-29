# slice_card

How the illustrated Fool card was sliced into a parallax shadow box (`apps/web/public/foolproof/*.webp`).
The artwork itself is **not** in this repo (its licence is unverified; see `NOTICE.md`).

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python slice.py  path/to/card.png  out/                      # six registered RGBA layers (2x)
.venv/bin/python inspect_layers.py path/to/card.png out/ sheet.png    # prints the recomposition error + a sheet
# then export as WebP, e.g. with Pillow: Image.open(p).save(q, "WEBP", quality=90, alpha_quality=95, method=6)
# and copy to apps/web/public/foolproof/fool-{bg,pipes,figure,near,dog,frame}.webp
```

Method, and why: polygons read by hand off a coordinate grid, refined with GrabCut; a guaranteed core so dark
legs on a dark wall are not lost; a smooth normalised-convolution fill for the background plate (OpenCV
inpainting smeared the gold frame's colours into it); a feathered "near" layer (a hard cut through a painted
wash would show as a seam); the frame keeps a window cut out of it. Success measure: the layers recompose to the
original at rest (mean abs difference about 0.6/255 for this art) and survive the extreme pointer shifts.

**For different artwork the polygons (`UPPER`, `LEG_L`, `LEG_R`, `STAFF`, `DOG`, `NEAR_*`, `PIPES`) and the
window rectangle (`rrect(...)`, and the `clip-path` percentages in `foolproof.css`) must be redone by hand.**
`FoolArtScene.tsx` lists the layers and their depth factors.
