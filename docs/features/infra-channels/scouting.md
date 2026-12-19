---
name: infra-channels-scouting
feature: infra-channels
type: scouting
date: 2026-12-19
commit: f5605e3
---

## What We're Doing

Orient infra-channels now that canonical buses and dynamic User 1 have landed; ensure infra-owned piano spatial-FX sends still populate the team User 1 layout.

## Findings

- **F1** — `docs/features/infra-channels/brief.md:12` — the legacy brief treats the house piano and four-piece kit as infrastructure because their stage-box inputs are fixed, and aims to remove their musician, input, and channel declarations from every team.
- **F2** — `docs/features/infra-channels/brief.md:12` and repository inventory — the brief predates consolidation: it describes 11 teams including Easter, while six retained assemblies exist now.
- **F3** — architecture G2 and V4 — infrastructure-owned channels render before team assembly, while which channels infrastructure owns is explicitly volatile. Expanding ownership is permitted terrain, but its layer boundary is load-bearing.
- **F4** ⚠ — architecture G5 and `docs/features/infra-channels/brief.md:36` — assembly placement is explicitly load-bearing, but the legacy brief removes piano and kit from each assembly's `channels:` map. Following that constraint would make placement implicit and contradict G5.
- **F5** ⚠ — architecture G3 and retained assembly inventory — input patch and shared processing are constant, but mute state, bus sends, monitor levels, and placement vary by team. The legacy brief groups those independently varying settings under one “infra channel” ownership concept.
- **F6** — `data/dsl/teams/*/assembly.yaml` — kick/snare/tom/overhead occupy channels 1/2/3/4 and stage-box inputs A.2/A.3/A.5/A.4 in every retained team; Levin and Morks mute the kit, while the other four teams do not.
- **F7** — `data/dsl/teams/{james,justin,morks,pankow}/assembly.yaml` — the church piano always uses A.1 but not a universal console channel: James and Justin use ch15; Morks and Pankow use ch13. Jonas uses ch13 for his own keyboard, and Levin uses ch13 for guitar and ch18 for church keys.
- **F8** — `data/dsl/teams/*/assembly.yaml` — no currently unused console channel in the 13–18 instrument range is the established piano position across all teams; normalizing piano to a fixed channel would be a team-layout migration, not a straight ownership lift.
- **F9** — `snapwright/dsl/renderer.py:278` — `infra_channels:` is keyed by console channel number. `_render_infra_channels` applies inherited identity, processing, fixed input routing, and stage-box labels directly to that number; it does not model an infrastructure source independently of team placement.
- **F10** — `snapwright/dsl/renderer.py:166` — team overrides are applied only while iterating `assembly.channels`, and each mapped name must exist in `assembly.musicians`. The legacy instruction to remove both maps while keeping team-specific tweaks has no implementation path in the current model.
- **F11** — `snapwright/dsl/renderer.py:185` — dynamic left User 1 receives only `resolved_by_ch`, which is populated from assembly channels. Infrastructure resolution is neither returned nor merged into that cache.
- **F12** — `snapwright/dsl/renderer.py:224` — User 1 layout is derived from each resolved channel's declared spatial-FX sends and mute state. An infra-owned piano omitted from `resolved_by_ch` cannot contribute a send strip even if its rendered channel has the send.
- **F13** — `data/dsl/teams/justin/assembly.yaml:60` — Justin's church piano declares `reverb_medium`; it currently produces the only church-piano spatial-FX control. Moving that piano entirely out of assembly under the legacy shape would drop this control.
- **F14** — `tests/test_control_surface.py:22` — the expected User 1 layout is independently derived only from assembly channels, so the current tests would encode the same omission rather than catch it.
- **F15** — `snapwright/dsl/infrastructure.py:950` — monitor and personal-mixer lookup already seed musician-to-channel resolution from fixed `infra_channels`, but this helper derives identity from the inherited filename and still assumes one fixed channel per infrastructure source.
- **F16** — `data/dsl/teams/*/assembly.yaml` — drum bus-send levels are identical across all retained teams, while kit mute state differs; piano house offsets vary slightly and Justin alone declares its spatial-FX send. Canonical defaults and team deltas can therefore be separated, but they cannot all be moved unchanged into one global rendered channel.
- **F17** — `uv run pytest -q` — the current baseline is green: 426 tests pass. The missing infra-owned User 1 interaction is prospective and has no current failing falsifier.
- **F18** [x] — operator — normalize the house piano and kit to fixed console channels rather than introduce source-based infrastructure ownership; existing team layouts may move → bearing §Agreed.
- **F19** — operator — standardize the house piano on ch15: the third channel on the CH13–24 surface strip. Kit remains on its already-universal ch1–4 positions.
- **F20** — `data/dsl/teams/{morks,pankow}/assembly.yaml` — ch15 is currently occupied by Beth's keys on Morks and Todd's guitar on Pankow; those team instruments must move for the house piano to standardize on ch15.
- **F21** — operator — moving existing layouts to clear the standardized positions is acceptable.
- **F22** — architecture G5 and operator — fixed infrastructure placement is an explicit exception to assembly-owned placement for permanently wired house sources; ordinary musician placement remains assembly-owned.
- **F23** — operator — the motivating failure is operational, not layout tidiness: a snapshot prepared for “no piano” has omitted the already-wired piano, then the team has requested it on stage and found no usable piano channel.
- **F24** — operator — drum kit, house piano, and bass are always wired and should always be present in every snapshot, regardless of the anticipated lineup.
- **F25** — retained assembly inventory — bass is already universally placed on ch5 / A.6; Jonas layers `musicians/mark-bass.yaml` over the shared bass profile, while Levin keeps an unassigned bass placeholder muted. Infrastructure ownership must preserve those team/person deltas.
- **F26** [x] — operator — on Morks and Pankow, swap the current ch13 and ch15 occupants: piano moves to ch15, while Beth's keys and Todd's guitar respectively move to ch13; instrument ordering itself is not important → bearing §Agreed.
- **F27** [x] — operator — exact channel order is subordinate to guaranteed availability; custom assembly placement would also be acceptable if infrastructure ownership still ensured the always-wired sources could not disappear → bearing §Agreed.
- **F28** — operator — add a durable architecture decision that drum kit, house piano, and bass are always wired and always present in rendered snapshots; do not make their precise channel order the architectural commitment.
- **F29** [x] — operator — an always-wired source omitted from the anticipated lineup starts muted at unity with canonical routing configured, not unmuted at a down fader → bearing §Agreed.
