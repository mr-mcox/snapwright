---
feature: bus-layout
type: bearing
date: 2026-12-19
commit: 2d4e9da
branch: main
status: implementing
parent: ./bearing.md
scouting: ./scouting.md
---

## Problem

Team assemblies still encode retired subgroups and captured live-mix levels. Canonicalizing their logical routing and gain staging first makes the later physical bus move structural rather than semantic. Terrain: [scouting.md](./scouting.md)

## Done When

- [x] All retained teams render with channel fader defaults and instrument-stream sends at unity.
      → render every retained `assembly.yaml`; audit resolved musicians for non-zero faders or instrument-stream sends
- [x] Every retained source uses only `drums`, `inst_house`, `inst_stream`, `vocals`, buses 9–11, and logical monitors as applicable.
      → repository audit finds no melodic, `back_vox`, or `stage_feed` sends/declarations
- [x] Piano starts at unity to stream and approximately -8 dB to house; Greg's area mic is stream-only at unity.
      → focused resolved-musician tests for James, Justin, Morks, and Pankow
- [x] Canonical gain staging follows the source; no retained assembly owns preamp gain or trim.
      → repository audit finds no retained assembly `preamp_gain`/`trim`; focused renders confirm generic guitar, church keys, Jonas keys, flute, and area mic resolve their source defaults
- [x] Youth is no longer a current render target.
      → `data/dsl/teams/youth/` is absent and all remaining teams render

## Approach

- Make unity the renderer default for every placed assembly channel while preserving Init's -144 dB for unplaced channels; team files retain only intentional exceptions. (→ scouting F38, F45, F53)
- Merge Justin and Morks melodic routes into the existing logical instrument pair before any physical numbers move. (→ scouting F7, F8, F32)
- Remove duplicate `back_vox` and James `stage_feed` routing while retaining the `Back Vox` personal-mixer assignments. (→ scouting F10, F12, F13, F14, F21)
- Keep stream sends at unity; preserve approximately -8 dB house offsets for the open grand and Justin's amplified e-guitar. (→ scouting F34, F36)
- Move canonical preamp gain and trim out of retained assemblies: generic guitar uses an acoustic-source starting point, church keys and Jonas's keyboard remain distinct sources, and James's flute/area-mic retain their resolved gain staging. (→ scouting F41, F44, F48, F50, F51, F52)

## Not Doing

- Physical bus renumbering, monitor routing, infrastructure tags, or control-bank target changes — handled by the sibling physical-layout bearing.
- Retuning source gain beyond the agreed generic guitar/church-keyboard baselines; James's flute and area-mic staging remain unchanged.
- Deleting `data/dsl/musicians/youth-vox.yaml` — only the inactive team is retired.

## Testing

Test-first by default. Exempt:
- `data/dsl/teams/youth/` deletion — covered by absence and retained-render checks.

## Recalibrate When

- If a retained route needs a non-unity stream send for a reason other than captured mix state, stop.
- If setting a shared musician fader to unity removes a documented team-specific exception, stop.
- If a retained assembly-local preamp value proves to be a deliberate contextual exception rather than captured state, stop.
- If any retired logical route feeds hardware outside the rendered bus/output graph, stop.

## Agreed

- Reset all retained channel fader defaults, not only routes already touched by bus consolidation. (→ scouting F38)
- A placed channel defaults mechanically to unity; an unplaced channel retains Init's -144 dB. (→ scouting F53)
- Normalize all retained instrument-stream sends now, not in a later cleanup. (→ scouting F32)
- Piano and area mic use unity stream; piano house remains about -8 dB, and area mic has no house route. (→ scouting F22, F29, F30, F36)
- Canonical preamp gain and trim are source-owned, not team-owned; future contextual exceptions remain possible but require an explicit reason. (→ scouting F46, F49)
- Generic guitar uses the plugged-in acoustic starting point; church keys use one canonical gain and Jonas's own keyboard remains distinct. (→ scouting F48, F50, F51, F52)
- Remove Youth rather than normalize its stale personal-mixer label. (→ scouting F15, F17)
