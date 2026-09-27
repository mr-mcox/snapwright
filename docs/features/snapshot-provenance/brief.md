---
feature: snapshot-provenance
date: 2026-06-28
commit: f9a2da9
branch: main
status: solution-space
read-when: resuming provenance design or starting the round-trip carrier test
---

## Problem

Saved `.snap` files come back from engineers with names like `James-2026-06-28`,
which record *when* they were saved but not *which team-template revision was
loaded* — and can't distinguish "loaded before the service, tweaked live, saved
after" from "only loaded after, never ran live." To promote recurring engineer
adjustments back into the team DSL via the evolution pipeline, the analyzer must
know which git revision of the team DSL each saved file started from. The file
is the only artifact that round-trips through the console + volunteer chain, so
provenance has to be recoverable from the file itself.

## Not Doing

- Random/non-deterministic seed. Reproducibility is the point — same DSL ⇒ same
  fingerprint ⇒ same embedded bits, with no sidecar nonce table to keep in sync.
- Steganography in float params (`eq.lq`, `eq.hq`, `in.set.dly`). The
  `0.997970223` / `0.100000001` sentinels in `docs/wing-param-map.md` are evidence
  the Wing re-quantizes floats; floats are carriers only if a round-trip proves
  otherwise.
- Audible or user-meaningful params (`in.set.trim`, `fdr`, audible EQ/gain,
  `name`/`icon` on used channels) — ever, regardless of capacity.
- A sidecar manifest as the primary mechanism. It can't survive the
  console+volunteer round trip.

## Constraints

- **Deterministic fingerprint.** `SHA(canonical JSON of the team snapshot, minus
  carrier fields)`, truncated to 48–64 bits. Canonicalization is over the
  *logical* snapshot (sorted keys, fixed float repr), independent of file layout.
- **Carrier = `tags` string on an always-muted infrastructure channel in the
  33–36 band** (e.g. Oscillator ch36), format `#sw-<base32-fingerprint>` with a
  magic + version prefix. Semi-overt: visibility aids debugging, it's not a bug.
- **Carrier registry.** A single declared list of `(path, kind)` carriers used by
  both the renderer (embed) and the analyzer (extract). `evolution/diff.py` must
  **ignore carrier paths** so provenance bits never get baked back into the team
  DSL as if they were audio intent.
- **Git index for resolution.** A script maps `git rev-list` of the team DSL →
  render → fingerprint, producing `{fingerprint: git-sha}`. The analyzer resolves
  a saved file's fingerprint to a git SHA and runs the existing diff pipeline
  against that checked-out baseline.
- **Detectable mismatch over silent wrongness.** Embed a version prefix so a
  future firmware using a carrier, or a schema change, produces a recognizable
  mismatch instead of a misattributed provenance.

## Escalation Triggers

- If the real-Wing load→save round-trip test shows the `tags` carrier does not
  survive intact, pause. The whole approach pivots on this; do not pick fallback
  carriers without revisiting the design.
- If no channel in the 33–36 band is safe to write a tag to (firmware strips
  tags on unused channels, etc.), pause.
- If `evolution/diff.py` cannot cleanly ignore carrier paths without masking
  genuine audio changes, pause — this is the bug that would corrupt the team DSL.
- If canonicalization can't produce a stable hash across re-renders of the same
  DSL (float repr, key ordering, dropped defaults), pause before trusting any
  git-index match.

## Decisions

[Populated during Phase 3. See decisions.md in this directory.]
