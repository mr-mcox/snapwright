---
feature: bus-layout
type: bearing
date: 2026-12-19
commit: 2d4e9da
branch: main
status: decomposed
scouting: ./scouting.md
---

## Problem

The current team DSL mixes obsolete routing, captured live-mix state, and physical console topology. Consolidating all three at once would make semantic changes difficult to distinguish from the bus renumber itself. Terrain: [scouting.md](./scouting.md)

## Done When

- [ ] Retained team DSL expresses one instrument pair, one vocal subgroup, and a unity stream reference.
      → all retained assemblies render and a repository audit finds no retired logical routes or non-unity retained stream/fader defaults
- [ ] The physical console layout places drums, instruments, vocals, and four monitors on buses 1–8 without changing their intended destinations.
      → bus-layout integration tests plus renders of every retained assembly

## Approach

- Separate team-semantic consolidation from physical bus migration so the latter consumes already-canonical logical routes. (→ scouting F39)
- Preserve logical personal-mixer groups independently of mix-bus retirement; `Back Vox` remains a P16 matrix, not bus 12. (→ scouting F12, F13, F14)
- Treat stream as the unity gain-staging reference and house routing as the destination offset. (→ scouting F30, F32)
- Keep broader control-surface redesign separate, but update or neutralize controls whose physical targets move or retire. (→ scouting F23, F24)

## Not Doing

- Legacy documentation deletion or reorganization — owned by a separate worktree.
- Durable gain-staging architecture documentation — owned by a separate worktree.
- Full control-surface redesign — follows physical bus layout.

## Testing

Test-first by default. Exempt:
- `data/dsl/teams/youth/` deletion — absence and retained-team rendering are the falsifiers.

## Recalibrate When

- If canonical team routing cannot be represented without assigning a physical bus number, stop.
- If a retained team needs a genuine non-unity stream-send or channel-fader default, stop.
- If retiring a route removes a physical output not represented elsewhere, stop.

## Agreed

- Retire bus 12 Back Vox routing, not its independent personal-mixer matrix. (→ scouting F10, F12-F14)
- Remove the inactive Youth team directory; retain Git history and the shared musician template. (→ scouting F17, F18, F19)
- Retire FX7 rather than apply instrument reverb globally. (→ scouting F20)
- Retire James's `stage_feed`. (→ scouting F21)
- Route James piano to house and stream, and Greg's area mic to stream only. (→ scouting F22, F29)
- Normalize retained stream sends and channel fader defaults to unity; house remains the acoustic-stage offset. (→ scouting F30, F31, F32, F33, F34, F35, F36, F37, F38)
