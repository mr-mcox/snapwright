---
feature: control-surface
name: control-surface-scouting
type: scouting
date: 2026-12-19
commit: 2469cf7
---

## What We're Doing

Orient control-surface now that the canonical bus layout has landed; reassess the legacy brief before committing to dynamic User 1 generation.

## Findings

- **F1** — `docs/features/control-surface/brief.md:17` — the legacy brief combines three outcomes: change the left/center startup pages, retain only the monitor and DCA/FX custom-control banks, and make User 1 reverb-send control vary by team.
- **F2** — `tests/test_infrastructure.py:585` — current tests require right User 1, left User 1, center Main, four fixed right User 1 strips, and four `ce_data.user` banks; the focused control-surface and bus-layout suite currently passes (36 tests).
- **F3** — `data/dsl/infrastructure.yaml:618` — current infrastructure declares right User 1 as Handheld, Headset, STREAM, HOUSE; left selects User 1; center selects Main; all four sidecar banks are active.
- **F4** — `snapwright/dsl/infrastructure.py:772` — selected-page numbering is already surface-specific: left User 1 is 6, center Main/User 1 are 2/5, and right Main/User 1 are 2/6. The legacy escalation condition has therefore already occurred.
- **F5** — `data/reference/sunday-starters/james-starter-2025-06-01.snap:ce_data.layer` — the older James starter and most retained Sunday starters record left `sel=2` and center `sel=4`; the newer James references record left `sel=6` and center `sel=2`. The captures establish the likely old and current states, but not which left channel range the operator means by “channels bank.”
- **F6** — `tests/test_team_consolidation.py:29` — the landed canonical layout fixes `reverb_medium` at bus 10 and `reverb_long` at bus 11 for every retained team.
- **F7** — `data/dsl/teams/james/assembly.yaml:111` — team assemblies express active FX sends on individual musicians; rendered channel placement supplies the physical channel, so the information needed to derive team-specific User 1 channel strips already exists without new team DSL.
- **F8** ⚠ — architecture G3 — User 1 content derived from team musicians and sends varies with the assembly, not infrastructure. The legacy brief’s dynamic direction is consistent with G3, but its statement that this merely “breaks the prior constraint” understates a load-bearing ownership correction.
- **F9** — architecture G2 and `snapwright/dsl/renderer.py:140` — infrastructure, including the current control surface, is applied by `snap_template()` before team musicians are resolved and rendered. Team-derived User 1 content therefore belongs in the assembly render layer after resolution, not in `_apply_control_surface`.
- **F10** — architecture D7 and `snapwright/dsl/infrastructure.py:866` — the renderer must completely own a page it writes. Dynamic generation must define the whole User 1 bank, including OFF content after the active strips, rather than patching only occupied positions.
- **F11** — architecture D8 — opaque `ce_data.user` custom-control banks deliberately remain verbatim sidecars because of their internal relationships. Trimming active banks is a data selection change; programmatically modelling those sidecars would contradict the current girder.
- **F12** — architecture V3 — control-surface and user-layer behavior is explicitly volatile. A reusable layout abstraction or generalized generation framework would stabilize ground the architecture says not to stabilize.
- **F13** [x] — operator — include all three spatial FX sends (`delay_slap`, `reverb_medium`, `reverb_long`) for unmuted assembly channels only → bearing §Agreed.
- **F14** [x] — operator — left opens on `CH13-24` (`sel=2`), not User 1, because User 1 is an advanced workflow → bearing §Agreed.
- **F15** — operator — User 1 is devoted to send-level adjustment: source attenuation stays on normal channel strips, while User 1 exposes each musician’s reverb sends; vocal sends occupy the left group and instrument sends the right group, with multiple sends for one musician adjacent.
- **F16** — `/Users/mcox/Documents/Wing Backup/2026-04-26/Sunday Starters/James.snap:ce_data.layer.L.6` — the backup confirms the intended Wing encoding and grouping: User 1 entries are `{type: SENDS, i: channel, dst: bus}`; vocal channels occupy strips 1–7, strip 8 is a separator, and instruments start at strip 9. Repeated channel numbers keep one musician’s multiple FX sends adjacent.
- **F17** — `/Users/mcox/Documents/Wing Backup/2026-04-26/snapshots/2025-08-10 James.snap:ce_data.layer.L.6` — a fuller example exposes vocal sends on strips 1–8 and instrument sends on 9–11; it includes buses 9, 10, and 11 (delay/slap, medium reverb, long reverb), including configured sends that were off or at `-144` in that capture.
- **F18** — `/Users/mcox/Documents/Wing Backup/2026-04-26/Sunday Starters/James.snap:ce_data.layer` — the snapshot names the left pages directly: `sel=1` is `CH1-12`, `sel=2` is `CH13-24`, `sel=3` is `CH25-36`, `sel=4` is `CH37-AUX`, `sel=5` is `BUSES`, and `sel=6` is `USER1`. Center `sel=4` is `BUSES`. Wing Edit experimentation is unnecessary to establish this mapping.
- **F19** — operator — the three sends express depth: delay/slap brings a source forward (often lead vocal), medium reverb places background vocals and some instruments, and long reverb pushes instruments back or adds song-specific space such as “It Is Well.”
- **F20** — `data/dsl/teams/james/assembly.yaml:168` — retained assemblies place instruments in channels 1–24 and vocals in channels 25–36, providing the existing boundary needed to group vocal sends before instrument sends without adding classification DSL.
- **F21** — operator — the two-tier workflow keeps startup safe for less-skilled operators: spatial FX buses remain unmuted but source sends start at zero, avoiding surprising “echoes”; skilled operators can open a preconfigured User 1 and raise the desired sends without laying out controls.
- **F22** ⚠ — `data/dsl/teams/james/assembly.yaml:111` and observed `uv run` renders — current retained DSL does not implement that safe startup. All six rendered teams leave buses 9–11 unmuted, but each has one or more unmuted channels with nonzero delay or medium-reverb sends (for example James ch25→bus9 at -17.97 dB and ch27→bus10 at -8.7 dB). Changing those sends to zero alters the assembly’s authored starting mix under G3 and D12; it is not merely control-surface layout.
- **F23** [x] — operator — keep spatial-FX buses unmuted, but render every declared spatial-FX source send at `-144`; declaration still places the control on User 1, while a skilled operator raises it live → bearing §Agreed.
- **F24** — `/Users/mcox/Documents/Wing Backup/2026-04-26/Sunday Starters/James.snap:ce_data.layer` — the dynamic sends belong to the left surface’s 24-strip User 1 bank; the right surface retains its 16-strip Handheld, Headset, STREAM, HOUSE User 1 bank. “Vocals left, instruments right” maps to left-bank strips 1–8 and 9–24, not to separate hardware surfaces.
