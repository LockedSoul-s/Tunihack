# NOTICE

This project builds on **AiSOC** (https://github.com/beenuar/AiSOC), MIT License, vendored in
`vendor/aisoc/`. The vendored tree is the upstream snapshot at commit `88764b2` with the modifications listed
below (everything else is byte-identical to upstream). The login footer keeps the attribution
("Foolproof · built on AiSOC · MIT-licensed").

## Modified in `vendor/aisoc/`

**Swarm.** `services/agents/app/swarm/swarm.py`: an `AISOC_SWARM_MAX_AGENTS` environment knob for the default
fan-out (stock default 5 unchanged when unset). Leave it unset or at 5: a lower value drops the benign
(defense) hypothesis (see `docs/FINDINGS.md`).

**Console theme and branding** (`apps/web`; reverting is removing one import, see `README.md`):
- *Added:* `src/styles/foolproof.css`; `src/components/foolproof/` (FogBackdrop, FoolCard3D, FoolArtScene,
  FoolCardVector, FoolMark, ScrollSequence, tests); `public/foolproof/*.webp` (the card layers).
- *Replaced:* `public/favicon.svg`.
- *Edited:* `src/app/layout.tsx` (stylesheet import, tab-title strings, theme colour),
  `components/layout/AppShell.tsx` and `Sidebar.tsx` (backdrop, scroll rail, wordmark),
  `src/app/login/page.tsx` (brand block, backdrop, the Fool card), `hooks/useBranding.ts` (default product
  name, colours, footer), `tailwind.config.ts` (the `brand-*` ramp to gold).
- *Severity colours preserved:* 35 style lines in 26 files that encode *low/info* as blue now use the `sky`
  ramp, because the gold accent remaps Tailwind's `blue-*`.
- *Tests:* brand fixtures in the Sidebar and BrandedDocumentTitle tests and two Badge snapshots were updated
  for the new wordmark and the `sky` swap. All 1,413 web tests pass.

**Pruned** (out of scope: defensive triage of endpoint logs, not deception, adversary emulation or ChatOps).
Each was an optional compose-profile service (`extras` / `chatops`) that nothing depended on:
- `services/honeytokens`, `services/purple-team`, `services/slack-bot`, `services/teams-bot`, and their
  service blocks in `docker-compose.yml` / `docker-compose.prod.yml`.
- Console pages `/honeytokens` and `/purple-team`, their sidebar entries, top-bar titles, sitemap line and
  `next.config.js` rewrites.
- **Deliberately left in place:** the api/agents ChatOps approval-delivery code (inert while
  `AISOC_SLACK_BOT_URL` / `AISOC_TEAMS_BOT_URL` are empty, the default), database migrations, the ingest
  `honeytoken` event class, generated connector-type data, Helm charts, upstream CI workflows and docs. Touching
  migrations or shared code risks breaking upgrades for no benefit. Upstream's own parity/drift gates
  (compose vs Helm, nav tests) are not run here and would flag these removals.
- A pulled `ghcr.io/beenuar/aisoc-web` image still contains the original console. The source changes take effect
  only when the web image is rebuilt from this tree (`bash scripts/stack.sh up UP_FLAGS=--build`).

## Third-party content to confirm before distribution

- **Card artwork: licence NOT verified.** `apps/web/public/foolproof/fool-*.webp` are layers sliced from a
  tarot-card illustration ("The Fool", cyberpunk style) supplied by the project owner. Its origin and licence
  were **not** verified by the authors of this layer, and it appears to be commercial game artwork. Before
  distributing, confirm you have the rights, or delete those files and use `<FoolCard3D variant="vector" />`,
  the drawn SVG Fool, which is original to this project. The card falls back to the vector Fool automatically
  if the files are missing.
- **Theme homage.** The names on the scroll rail (Seer, Clown, Magician, …) and the "gray fog", "Sequence" and
  "The Fool" imagery are a fan homage to the web novel *Lord of the Mysteries* by Cuttlefish That Loves Diving.
  This project is not affiliated with or endorsed by its author or publishers. Replace the names in
  `components/foolproof/ScrollSequence.tsx` if you distribute commercially.

## Licences

Imported Sigma rules inside AiSOC are under the Detection Rule License (DRL 1.1); their attribution
requirements are handled by AiSOC's engine. Our additions (`services/`, `deploy/`, `scripts/`, `prompts/`,
`docs/`, and the `foolproof` theme code) are released under the MIT License (see `LICENSE`), **excluding** the
third-party artwork above.
