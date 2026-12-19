---
name: infra-channels
feature: infra-channels
type: bearing
date: 2026-12-19
commit: f5605e3
branch: main
status: implementing
scouting: ./scouting.md
---

## Problem

The drum kit, house piano, and bass are permanently wired, but lineup-specific snapshots can omit a source that the team then decides to use on stage. Every snapshot must carry these sources from infrastructure while preserving team-specific identity, mute, routing, monitor, personal-mixer, and spatial-FX behavior. Terrain: [scouting.md](./scouting.md)

## Done When

- [x] Every retained team renders the kit, house piano, and bass from infrastructure-owned base configuration, even when no player was anticipated.
      → `tests/test_infrastructure.py::TestInfraChannels`
- [x] The current fixed layout renders kit on ch1–4 / A.2–A.5, bass on ch5 / A.6, and piano on ch15 / A.1.
      → retained-team assertions in `tests/test_infrastructure.py`
- [x] Team-specific identity, mute, bus-send, monitor, and personal-mixer behavior for those sources is preserved after the ownership move.
      → focused retained-team assertions in `tests/test_team_consolidation.py` and `tests/test_personal_mixer.py`
- [x] Justin's declared piano medium-reverb send renders silent at startup and appears on left User 1; teams without a declared piano spatial-FX send gain no control.
      → `tests/test_control_surface.py`
- [x] Morks swaps piano/beth-keys across ch13/ch15 and Pankow swaps piano/todd-guitar across ch13/ch15 without changing source, input, routing, monitor, or personal-mixer intent.
      → retained-team render assertions for Morks and Pankow
- [x] Durable architecture records that kit, house piano, and bass are always wired and present without making exact channel order a girder.
      → `docs/architecture/README.md` and `docs/architecture/decisions.md`
- [x] The full suite and lint pass.
      → `uv run pytest -q && uv run ruff check .`

## Approach

- Infrastructure guarantees that kit, house piano, and bass exist in every rendered snapshot; a lineup can mute or specialize them but cannot make the wired sources disappear. (→ scouting F23, F24, F25)
- The implementation uses their current standardized positions—kit ch1–4, bass ch5, piano ch15—without making exact channel order part of the durable architecture contract. (→ scouting F19, F26, F27, F28)
- Team assemblies express only team-varying deltas for infrastructure sources; the renderer combines those deltas with the infrastructure-resolved source before rendering downstream behavior. (→ scouting F3, F5, F10, F16)
- The combined resolved channel set is authoritative for sends, tags, monitors, personal mixer, and dynamic User 1, rather than maintaining separate feature-specific views of infrastructure channels. (→ scouting F11, F12, F15)

## Not Doing

- Optional percussion, guitars, vocals, or non-house keyboards — they remain team-owned.
- New processing, gain staging, send levels, or mix decisions for kit, piano, or bass.
- A general automatic channel-layout system; exact ordering remains an implementation choice, not architecture.

## Testing

Test-first by default. Exempt:
- Nothing.

## Recalibrate When

- Fixed placement requires changing a source's input or routing intent rather than only swapping channel positions, stop and reconsider assembly-selected placement.
- A team-specific processing block diverges from the infrastructure source rather than overlaying it, stop.
- Infrastructure ownership cannot guarantee kit, piano, and bass are present without duplicating their full configuration in each assembly, stop.
- Personal-mixer or User 1 controls cannot be derived from the combined resolved channel set, stop.

## Agreed

- Guarantee kit, house piano, and bass in every snapshot, not only snapshots whose anticipated lineup includes them. (→ scouting F23, F24)
- Use ch15 for piano now and swap Morks/Pankow ch13 occupants into the vacated position; instrument order carries no mixing intent. (→ scouting F19, F26)
- Keep exact placement out of the durable architecture commitment; assembly-selected placement remains an acceptable fallback if fixed placement stops being the simpler mechanism. (→ scouting F27, F28)
- Treat always-wired infrastructure sources as a narrow exception to G5, not a change to ordinary musician placement. (→ scouting F22, F24)
- Start an always-wired source omitted from the lineup muted at unity with canonical routing ready, not unmuted at a down fader. (→ scouting F29)
