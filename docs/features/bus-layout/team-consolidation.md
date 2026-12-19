---
feature: bus-layout
type: bearing
date: 2026-12-19
commit: 2d4e9da
branch: main
status: orienting
parent: ./bearing.md
scouting: ./scouting.md
---

## Problem

Team assemblies still encode retired subgroups and captured live-mix levels. Canonicalizing their logical routing and gain staging first makes the later physical bus move structural rather than semantic. Terrain: [scouting.md](./scouting.md)

## Done When

- [ ] All retained teams render with channel fader defaults and instrument-stream sends at unity.
      → render every retained `assembly.yaml`; audit resolved musicians for non-zero faders or instrument-stream sends
- [ ] Every retained source uses only `drums`, `inst_house`, `inst_stream`, `vocals`, buses 9–11, and logical monitors as applicable.
      → repository audit finds no melodic, `back_vox`, or `stage_feed` sends/declarations
- [ ] Piano starts at unity to stream and approximately -8 dB to house; Greg's area mic is stream-only at unity.
      → focused resolved-musician tests for James, Justin, Morks, and Pankow
- [ ] Gain staging that follows a source lives in its musician file, not James's team assembly.
      → James resolves the same flute trim and area-mic preamp/trim after their assembly declarations are removed
- [ ] Youth is no longer a current render target.
      → `data/dsl/teams/youth/` is absent and all remaining teams render

## Approach

- Normalize shared musician defaults to a unity starting fader, with team files retaining only intentional destination offsets. (→ scouting F30, F37, F38)
- Merge Justin and Morks melodic routes into the existing logical instrument pair before any physical numbers move. (→ scouting F7, F8, F32)
- Remove duplicate `back_vox` and James `stage_feed` routing while retaining the `Back Vox` personal-mixer assignments. (→ scouting F10, F12, F13, F14, F21)
- Keep stream sends at unity; preserve approximately -8 dB house offsets for the open grand and Justin's amplified e-guitar. (→ scouting F34, F36)
- Move James's source-level flute trim and area-mic preamp/trim into their musician files without changing resolved values. (→ scouting F41)

## Not Doing

- Physical bus renumbering, monitor routing, infrastructure tags, or control-bank target changes — handled by the sibling physical-layout bearing.
- Changing established preamp/trim values — ownership moves to musician files, but retuning remains operational.
- Deleting `data/dsl/musicians/youth-vox.yaml` — only the inactive team is retired.

## Testing

Test-first by default. Exempt:
- `data/dsl/teams/youth/` deletion — covered by absence and retained-render checks.

## Recalibrate When

- If a retained route needs a non-unity stream send for a reason other than captured mix state, stop.
- If setting a shared musician fader to unity removes a documented team-specific exception, stop.
- If any retired logical route feeds hardware outside the rendered bus/output graph, stop.

## Agreed

- Reset all retained channel fader defaults, not only routes already touched by bus consolidation. (→ scouting F38)
- Normalize all retained instrument-stream sends now, not in a later cleanup. (→ scouting F32)
- Piano and area mic use unity stream; piano house remains about -8 dB, and area mic has no house route. (→ scouting F22, F29, F30, F36)
- James flute and area-mic gain staging moves to musician files, preserving the existing resolved values. (→ scouting F41)
- Remove Youth rather than normalize its stale personal-mixer label. (→ scouting F15, F17)
