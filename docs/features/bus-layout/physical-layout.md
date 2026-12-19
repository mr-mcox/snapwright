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

After team routing is canonical, the console still carries obsolete melodic buses, monitors at 13–16, and stale controls/tags tied to the old physical map. The physical layout should put the live-mix surface on buses 1–8 without reintroducing semantic routing changes. Terrain: [scouting.md](./scouting.md)

## Done When

- [ ] Buses 1–8 are drums, instrument house, instrument stream, vocals, and monitors 1–4; buses 12–16 remain at safe Init defaults.
      → infrastructure tests plus rendered bus snapshot assertions
- [ ] Monitor sends, talkback, outputs, P16 Drums Mon, and the active monitor control bank all resolve to buses 5–8.
      → focused infrastructure, personal-mixer, and control-bank tests
- [ ] Only buses 9–11 are effect returns; their channel sends start disengaged, house routing remains near unity, and stream routing is the explicit -10 dB FX exception.
      → send-renderer tests, infrastructure assertions for all three bus outputs, and retained-team renders
- [ ] Only DCA 5 `FX` and mute groups 7 `Monitors` / 8 `Worship` remain declared; monitor buses carry `#M7`, worship channels retain `#M8`, and FX buses 9–11 carry `#D5`.
      → tag and infrastructure tests
- [ ] Ordinary channels omitted from `main_on` do not reach house; handheld, headset, and computer still do.
      → renderer tests covering fresh channels and thin infra-channel overrides

## Approach

- Change the shared monitor policy to buses 5–8 and derive send modes and logical monitor lookup from it. (→ scouting F25, F26)
- Rebuild buses 2–8 around the canonical logical routes; retire FX7 and leave buses 12–16 at Init defaults rather than moving hidden behavior forward. (→ scouting F20, F21)
- Update physical monitor controls atomically and neutralize stale Back Vox controls that would otherwise target Monitor 1 or retired bus 12. (→ scouting F23, F24)
- Retain only DCA 5 and mute groups 7–8; monitor membership is `#M7` without restoring obsolete DCA 7. (→ scouting F27)
- Normalize buses 9–11 to `main.2.lvl: -10 dB`; FX returns intentionally sit below the unity stream reference because reverberant effects present more prominently in stream. (→ scouting F42, F43)

## Not Doing

- Team routing/gain-stage normalization — prerequisite sibling `team-consolidation.md`.
- Trimming active user banks or dynamically generating User 1 effect controls — follow-on control-surface work.
- Replacing retired FX7 with another instrument reverb.

## Testing

Test-first by default. Exempt:
- Nothing.

## Recalibrate When

- If omission from infrastructure does not restore a retired bus/DCA/mute-group slot to safe Init state, stop.
- If moving monitors changes a physical output destination rather than only its source bus number, stop.
- If direct-main defaulting overwrites an explicit infrastructure route during a thin team override, stop.

## Agreed

- Retire FX7 rather than move it onto the consolidated stream instrument bus. (→ scouting F20)
- Retire bus 12 Back Vox and James stage feed; neither receives a replacement physical bus. (→ scouting F10, F21)
- Preserve the P16 Back Vox matrix independently of retired bus 12. (→ scouting F12, F13, F14)
- Treat all three retained FX returns, including Delay/Slap, as the explicit -10 dB stream-routing exception. (→ scouting F42)
