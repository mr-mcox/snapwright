---
feature: bus-layout
type: scouting
date: 2026-12-19
commit: 2d4e9da
---

## What We're Doing

Consolidate the bus layout now that the foundation refactor is complete. Before deciding bus 12's place in that layout, determine whether it is an effect channel, a background-vocal subgroup, or obsolete alongside the existing vocals bus.

## Findings

- **F1** — operator — delay/rhythm has not been used for a while; the operator is inclined to treat bus 12 as background vocals, while questioning whether that duplicates the existing vocals sub-bus.
- **F2** — `data/dsl/infrastructure.yaml:372-412` — buses 9-11 are actual effect returns: each has an FX insert (`FX6`, `FX5`, or `FX2`) and belongs to DCA 5 (`FX`).
- **F3** — `data/dsl/infrastructure.yaml:414-426` — bus 12 is named `Back Vox`, has no FX inserted in either slot, starts at -144 dB, and is nevertheless tagged into DCA 5 (`FX`). The file's `FX return buses 9-12` grouping therefore disagrees with bus 12's configured signal path.
- **F4** — `data/dsl/teams/james/assembly.yaml:121-154` — James routes four background vocal channels to both `vocals` and `back_vox`; bus 12 is a parallel vocal subgroup, not their only route.
- **F5** — `data/dsl/teams/levin/assembly.yaml:89-110` — Levin likewise routes its background vocalists to both `vocals` and `back_vox`.
- **F6** — `data/dsl/teams/morks/assembly.yaml:104-116` and `data/dsl/teams/pankow/assembly.yaml:116-144` — Morks and Pankow also duplicate selected vocal sends across `vocals` and `back_vox`.
- **F7** — `data/dsl/teams/justin/assembly.yaml:15-18,89-104` — Justin explicitly uses only the vocals bus and describes the absence of a separate `back_vox` bus as intentional.
- **F8** — `data/dsl/teams/james/assembly.yaml:226-239` and `data/dsl/teams/levin/assembly.yaml:156-168` — current assemblies map `vocals` to bus 6 and `back_vox` to bus 12. No current assembly declares `delay_rhythm`; four declare `back_vox`, while the remaining current teams omit bus 12.
- **F9** — `docs/investigations/naming-inventory.md:161-178` — older Sunday Starter snapshots used bus 12 inconsistently: James called it `Back Vox`, while five others called it `Delay/Rhythm`. This is provenance for the ambiguity, not evidence of a current delay routing.
- **F10** [x] — operator — retire bus 12 and its duplicate `back_vox` sends; independent background-vocal grouping remains available through the personal-mixer matrix → §Agreed
- **F11** — operator — scout the actual routing before deciding bus 12.
- **F12** — `data/dsl/infrastructure.yaml:747-758` — personal-mixer slot 7 is a `Back Vox` group and therefore receives its own Wing matrix; slot 16 separately exposes `monitor_4` as `Drums Mon`.
- **F13** — `snapwright/dsl/renderer.py:645-678` — a personal-mixer group is independent of mix buses: assembly members send directly to the slot's `MX<n>` matrix, which the P16 receives as its own channel.
- **F14** — `data/dsl/teams/james/assembly.yaml:309-317` and `data/dsl/teams/justin/assembly.yaml:241-248` — both James and Justin populate the `Back Vox` personal-mixer group; Justin proves this grouping works without a bus-12 `back_vox` send.
- **F15** [x] — operator — if Youth remains, normalize its `Youth Vox` personal-mixer label to `Back Vox`, not a silently ignored team-specific label → §Agreed
- **F16** — operator — legacy documentation cleanup will happen separately; this feature must not delete or reorganize legacy docs.
- **F17** [x] — operator — remove the inactive Youth team directory rather than migrate or normalize it; Git remains the archive → §Agreed
- **F18** — `data/dsl/teams/youth/assembly.yaml:1-285` and `data/dsl/teams/youth/youth-team.snap` — Youth consists of one assembly and one Git LFS snapshot pointer; repository search finds no references outside that directory and the shared `musicians/youth-vox.yaml` template.
- **F19** — `git log -- data/dsl/teams/youth` — Youth was introduced in snapshot commits and has no independent feature history, so Git remains the archive if the directory is removed.
- **F20** [x] — operator — retire FX7 with melodic bus 5, not globally apply reverb to the consolidated instrument-stream bus → §Agreed
- **F21** [x] — operator — retire James's `stage_feed` bus and its four active vocal sends, freeing bus 8 for Monitor 4 → §Agreed
- **F22** [x] — operator — route James's piano to `inst_house` and `inst_stream`; route Greg's area mic to `inst_stream` only, falling back to intentionally unrouted only if stream-only routing proves difficult → §Agreed
- **F23** — `data/dsl/user_banks/monitors.json:1-30` — the active monitor bank directly targets buses 13-16; it must move atomically with monitors even though broader control-surface work is deferred.
- **F24** — `data/dsl/user_banks/vocals.json:9-14` and `data/dsl/user_banks/fx_sends.json:23-29` — active controls still target the retiring Back Vox bus (currently universal channel 53/bus 5 and 60/bus 12). After renumbering, leaving the former target intact would make the Back Vox control operate Monitor 1; these stale controls must be neutralized atomically, while broader bank trimming remains deferred.
- **F25** — `snapwright/dsl/constants.py:3-8` — foundation centralized monitor identity, but the set and mix partition still encode the old 13-16 layout; bus-layout changes the shared policy rather than rediscovering four independent thresholds.
- **F26** — `data/dsl/musicians/handheld.yaml:8-10`, `data/dsl/musicians/headset.yaml:8-10`, and `data/dsl/infrastructure.yaml:663-680` — the direct-to-main exceptions are already explicit for handheld, headset, and computer; the old brief's warning that handheld/headset still need patching is stale.
- **F27** — `data/dsl/infrastructure.yaml:587-609` — current infrastructure declares DCA slots 1-16 and mute groups 1-8. “Retain only DCA 5” means all other DCA declarations return to Init defaults; retained mute groups are 7 (Monitors) and 8 (Worship), with Worship continuing muted on load.
- **F28** — `data/dsl/teams/pankow/assembly.yaml:71-77` and `data/dsl/teams/justin/assembly.yaml:62-68` — two piano routes use nearly equal attenuation on house (-7.8) and stream (-8.2), indicating common source gain was encoded in both sends rather than the stream send serving as unity reference.
- **F29** [x] — operator — set Greg's area mic `inst_stream` send to unity → §Agreed
- **F30** — operator — stream is the gain-staging reference: input gain establishes nominal source level, channel faders and source-to-stream routing start at unity, and house or other destinations are offsets from it.
- **F31** — repository-wide assembly audit — current `inst_stream`/melodic-stream sends range from about +0.9 to -9.9 dB; some encode historical stream gain in the send rather than unity as the reference, so the new principle exposes drift beyond the routes already being migrated.
- **F32** [x] — operator — consolidation should normalize retained instrument-stream routing to the unity-reference model, while architecture documentation is being added separately in another worktree → §Agreed
- **F33** — repository-wide assembly audit — only three retained routes differ from stream unity by more than 5 dB: Justin piano -8.2 dB, Justin optional/muted e-guitar -9.9 dB, and Pankow piano -8.2 dB.
- **F34** — `data/dsl/teams/justin/assembly.yaml:62-68,79-87` and `data/dsl/teams/pankow/assembly.yaml:71-77` — the old paired attenuation should not move to the channel fader: both pianos become fader 0 / stream 0 / house about -8; Justin e-guitar becomes fader 0 / stream 0 / house about -8, plausibly offsetting its audible stage amp in the room.
- **F35** — operator — do not write the durable stream-reference architecture here; a separate worktree owns that documentation.
- **F36** — operator — piano is a grand; unity to stream and about -8 dB to house is a reasonable acoustic-stage offset when the lid is open. Justin's e-guitar house attenuation may likewise compensate for its stage amp.
- **F37** — repository-wide fader audit — non-unity template faders include the shared kit (kick -3.33, snare -6.89, tom -0.72, overhead +3.46), James flute -8.32, Pankow flute -8, several James vocals, and Greg's area mic -6.57. These mix-state values conflict with a strict unity-start baseline but are broader than bus consolidation.
- **F38** [x] — operator — reset all retained channel fader defaults to unity rather than preserve historical mix-state values → §Agreed
- **F39** — coding-workflow scope tripwire — gain-stage normalization touches shared musician templates and every retained team independently of physical bus renumbering; it has its own verifiable outcome and should be a prerequisite child bearing rather than being buried in bus-layout.
- **F40** — operator — inclined to split a separate “make the change easy” bearing for team consolidation.
- **F41** — `docs/architecture/decisions.md` D3 in the architecture worktree — preamp gain and trim follow the musician/source, not the team; James currently violates this for flute trim and area-mic preamp/trim.
- **F42** [x] — operator — FX returns are an intentional exception to stream-as-unity because reverb is more prominent in stream than house; normalize buses 9–11 (including Delay/Slap) to `main.2.lvl: -10 dB`, with house near unity → §Agreed
- **F43** — `data/dsl/infrastructure.yaml:372-412` — current stream levels are bus 9 -11.7, bus 10 -12.2, and bus 11 -10.96; normalizing all three to -10 makes the exception explicit rather than preserving captured drift.

- **F49** [x] — operator — preamp gain is source-owned; a team may eventually carry a deliberate contextual override or offset, but the canonical value must not be team-owned → §Agreed
- **F50** [x] — operator — `piano.yaml` represents the church keyboard with one canonical gain; `jonas-keys.yaml` represents Jonas's own keyboard separately → §Agreed
- **F51** [x] — operator — generic `guitar` may be treated as plugged-in acoustic guitar with one solid starting gain, analogous to a generic vocal source → §Agreed
- **F52** — `data/dsl/musicians/{piano,acoustic-guitar}.yaml` — both existing generic source profiles use 38 dB preamp gain; the retained assembly-local keyboard values (25.5 and 40.5) and guitar values (23, 28, and 40.5) are captured alternatives rather than a consistent canonical default.
- **F53** — `snapwright/dsl/renderer.py:161-171` — assembly placement provides the mechanical used/unused boundary: set each channel named in `assembly.channels` to unity before applying its resolved explicit fader, while channels absent from that map retain Init's -144 dB. This preserves explicit exceptions and leaves unused channels down.
- **F44** — `data/dsl/teams/{james,jonas,levin,morks}/assembly.yaml` — D3 tension extends beyond James's flute and area mic: retained assemblies own preamp gain for six additional entries. The declarations vary from 23–40.5 dB for guitar and 25.5–40.5 dB for the church keyboard, reflecting captured alternatives rather than one source-owned baseline.
- **F45** — `snapwright/dsl/renderer.py:300-312` and `data/reference/Init.snap` — omission does not currently render the D12 default: the renderer writes a channel fader only when resolution contains one, while Init channels start at -144 dB. Therefore removing explicit unity declarations safely requires the renderer to establish 0 dB for each assembly channel before applying an explicit exception.
- **F46** [x] — operator — expand team consolidation so retained layouts finish aligned with D3 rather than knowingly leaving assembly-owned gain staging → §Agreed
- **F47** — `data/dsl/musicians/mark-bass.yaml` and `data/dsl/teams/jonas/assembly.yaml:50-69` — the existing source-specific overlay pattern separates a reusable instrument-processing profile from person-specific identity and preamp gain; Justin guitar currently lacks such an overlay even though his 28 dB gain is attached to a person-named assembly entry.
- **F48** [x] — operator — treat generic guitar as plugged-in acoustic and generic keys as the church keyboard; discard captured team-local gains in favor of their source defaults, while keeping Jonas's own keyboard distinct → §Agreed