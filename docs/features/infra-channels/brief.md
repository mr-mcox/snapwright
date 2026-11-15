---
feature: infra-channels
date: 2026-09-27
commit: 996ef75
branch: main
status: orienting
read-when: "after bus-layout lands — sends and bus references assume the new numbering"
---

## Problem

Piano (A.1) and the standard drum kit (kick A.2, snare A.3, overhead A.4, tom A.5) are
wired the same way on every team — they're the house kit, always on stage — but are
declared fresh in all 11 team assemblies. Congas, djembe, and bongos are genuinely
optional per team and stay in assembly; piano and the 4-piece kit are not.

This creates configuration fatigue and drift: whenever a new team is set up, someone has to know to manually copy the boilerplate standard kit and piano configurations in, risking mistakes.

## Not Doing

- Congas, djembe, bongos, or any other percussion beyond the standard kit (confirmed —
  not an inference) — genuinely per-team optional, stay in assembly
- Reverb send levels or on/off defaults — that's the `bus-layout` feature's concern
  (applies to all channels, not just infra ones)
- New processing/EQ for kit or piano channels — inherited config is unchanged, only
  ownership of the declaration moves

## Constraints

- Add piano, kick, snare, overhead, tom to `infra_channels:` in `infrastructure.yaml`,
  same pattern as the existing ch37/ch38 handheld/headset entries (`inherits:` +
  `input:`), at their universal stage-box slots: piano A.1, kick A.2, snare A.3,
  overhead A.4, tom A.5
- Jonas, Levin, and Easter don't use piano today — they get it inherited muted by
  default, same as Morks already does for its unconfirmed drummer
- Remove kick/snare/overhead/tom/piano from `musicians:`, `inputs:`, and `channels:` in
  all 11 team assemblies; team-specific tweaks (drum bus levels, monitor mixes) stay in
  assembly as overrides on the infra-declared channel — same override pattern ch37/ch38
  already use
- Channel numbers (not just stage-box inputs) are also consistent across teams for the
  kit — verify this holds before assuming a single fixed `ch:` per instrument; if any
  team's kit occupies a different channel slot, that's a per-team override, not a
  contradiction of the fixed-position premise

## Escalation Triggers

- If any team's kick/snare/overhead/tom or piano has processing that diverges from the
  shared `musicians/kick.yaml` etc. templates (not just fader/send tweaks), pause —
  that's a per-team override question, not a straight lift into infra
- If moving piano or kit channels out of assembly breaks a team's personal-mixer slot
  references (`Drum Set`, `Piano` slots), pause

## Decisions
(populated during implementation)
