---
feature: value-normalization
date: 2026-03-09
commit: 6e48f10
branch: main
status: compacting
read-when: "starting implementation"
---

## Problem

DSL source files contain floating-point noise captured from real service snapshots:
faders at -0.1 dB when the intent was 0, sends at -3.08 when the intent was -3.
This makes diffs between snapshot cycles full of sub-threshold chatter, obscuring
meaningful changes (Anna's gain is consistently up, Jen's threshold is consistently
lower). Before beta, the sources need a single quantization pass to establish a clean
starting point for evolution tracking.

## Not Doing
- Modifying source files in place — originals stay immutable
- A configurable coarse/fine system — one well-chosen set of tolerances per type
- Quantizing boolean, enum, or string fields
- Special-casing infrastructure.yaml — same rules apply; FX algorithm params, dynamics timing,
  and threshold values aren't faders/levels/EQ gain/EQ freq/preamp gain so they pass through
  unchanged by definition, no allowlist needed

## Constraints

- CLI input can be a file or a directory: `snapwright normalize <path> --output <path>`
  - File mode: normalizes a single YAML file, `--output` is the destination file path
  - Directory mode: walks the tree, normalizes all YAML files, `--output` is the destination directory (mirrors structure)
- Tolerances are named constants (not config): faders/levels to nearest **1.0 dB**, EQ gain to nearest 0.5 dB, EQ frequency to nearest 5 Hz (includes HPF/LPF filter frequencies), preamp gain to nearest 0.5 dB
- Values outside any threshold are passed through unchanged
- **-144 dB is a sentinel** ("fully off") — never quantized, always passed through unchanged
- Source files are never overwritten — the command always writes to a separate output location
- Output files are valid DSL (parseable by existing loader/schema) — normalization does not restructure YAML

## Escalation Triggers

- If any rounded value would fail schema validation (e.g. a frequency rounded out of a valid range), pause
- If the 1.0 dB fader step would collapse intentionally different sends to the same value, pause

## Decisions

- **Fader step is 1.0 dB, not 0.5 dB.** Wing encoding noise on bus faders reaches ±0.55 dB, which
  exceeds the ±0.25 dB capture radius of a 0.5 dB grid — values like -0.38 snap to -0.5 instead of 0.
  1.0 dB grid cleans all the observed noise correctly.
- **HPF/LPF frequencies are included in the 5 Hz rule.** 5 Hz difference at ≤300 Hz is sub-2%; the
  brief's earlier note about 101.7 Hz being intentional was revisited — 101.7 → 100 is acceptable.
- **GEQ band values use the 0.5 dB EQ gain rule.** FX13 GEQ is currently a placeholder at near-flat;
  the small values (-0.25, -0.75) are noise, not intent.
- **Infrastructure.yaml follows the same rules as musician DSL files.** No special treatment needed.
  `fdr` and routing `lvl` fields are levels; FX params, dynamics timing, thresholds don't match any
  normalizable category and pass through unchanged.