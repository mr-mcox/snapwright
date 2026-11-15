---
feature: bus-layout
date: 2026-09-27
commit: 996ef75
branch: main
status: orienting
read-when: "after foundation-refactor lands"
---

## Problem

Instrument buses are split rhythm/melodic (buses 2-5), though only 2 of the 7 remaining teams still
send to the melodic pair — justin and morks. Jonas still declares the old melodic buses,
but with no sends, so it's stale config rather than active routing. Monitors sit at buses
13-16 while buses 4-5 and 7-8 sit empty. This was already decided in `docs/decisions.md`
(2026-03-08, "Bus architecture: consolidate to single instrument bus pair") but never
implemented. Moving monitors down to the freed slots (5-8) puts the whole live-mix surface
— drums, instruments, vocals, monitors — in the first 8 fader-bank scrolls, FX returns
after.

Separately: Morks (and likely other teams) route regular channels to mains in addition
Second, runaway reverbs: Reverb sends default to active. Volunteers who don't know how to manage reverbs load a scene and get mysterious "echos" or risk feedback. Reverbs should default to muted so that only experienced operators dialing them in on User 1 make them active.
to sub-buses — the renderer only writes `main.1.on` when a channel explicitly sets
`main_on`; anything that omits it falls through to Init.snap's `true` default. Only
handheld, headset, and computer should ever reach mains directly.

## Not Doing

- A *mechanism* for rebuilding tags — `tags-ownership` (done, status: `compacting`, not
  future work) already decided channel tags are built by a pure function from
  assembly-declared DCA/mgrp lists, and bus tags are literal strings in
  infrastructure.yaml carried by hand. Neither mechanism changes here. What *does*
  change: the literal tag strings on buses whose content is moving (see Constraints)
- DCA *renumbering of the one kept group* — DCA 5 "FX" keeps its number and name;
  only the phantom groups around it are removed (see Constraints)
- Personal mixer slot changes — slots reference logical bus names (e.g. `monitor_4`),
  not raw numbers; no changes needed there
- Assembly-level bus 12 name overrides (Back Vox vs Delay/Rhythm) — orthogonal to
  this renumbering, left as-is

## Constraints

New bus map (9-12 unchanged, 13-16 freed and left at Init default):

| # | Old | New |
|---|---|---|
| 1 | Drums | Drums (unchanged) |
| 2 | Rhythm/House | Inst/House (absorbs Melodic/House sends) |
| 3 | Rhythm/Stream | Inst/Stream (absorbs Melodic/Stream sends; FX7 postins moves here) |
| 4 | Melodic/House | Vocals (content moves from old bus 6) |
| 5 | Melodic/Stream | Monitor/1 (content moves from old bus 13) |
| 6 | Vocals | Monitor/2 (content moves from old bus 14) |
| 7 | stream utility (unused) | Monitor/3 (content moves from old bus 15) |
| 8 | unused | Monitor/4 (content moves from old bus 16) |

- Bus `tags:` fields are literal strings in infrastructure.yaml (per `tags-ownership`'s
  decision log) — carry each bus's tag string forward to its new number along with
  `name`/`fdr`/`color`, same mechanical move. Two things fall out of the renumber,
  not optional:
  - Buses 1-7 currently carry `#M5` (Inst All) / `#M6` (Vox All) — both mgrp slots
    this feature removes. Strip these tags; the mute groups they reference no longer
    exist in the DSL
  - Monitor buses (new 5-8) currently carry **no tags at all** — `tags-ownership`'s
    original problem statement flagged this ("Monitor buses lost #D7 and #M7") but it
    was never closed. Add `tags: "#M7"` (Monitors mgrp, retained by this feature) to
    all four new monitor bus entries while rewriting them anyway

- Renderer hardcodes "monitors = bus ≥ 13" in four places that all need the new set
  `{5,6,7,8}`: `_apply_sends`'s PRE/POST branch (`renderer.py`), `_build_infra_channel_sends`
  (`infrastructure.py` ~L474), `_apply_aux_structural_defaults`'s `_AUX_POST_BUSES`/
  `_AUX_PRE_BUSES` (`infrastructure.py` ~L580-586), and `_MONITOR_BUS_NUMBERS`
  (`infrastructure.py` ~L636)
- infrastructure.yaml: rewrite `buses:` 2-8 per the table; `cfg.talk.A` keys move
  B13-B16 → B5-B8; `mgrp:` trims to `7: Monitors` + `8: Worshp` only (slots 1-6 removed,
  revert to Init defaults); `dca:` trims to `5: FX` only (slots 1-4, 6-8 removed, revert
  to Init defaults) - confirmed with the operator that volunteers never touch DCA
  faders directly, and DCA 5 is the only one any custom control bank references
  (`dca_fx` bank's strip 1 is `enc.dca: "FX"` — that's the one dependency, keep it
  intact); `mains.2.dyn.output` → -9.5
  (`user_banks.active` trim is `control-surface`'s concern, not this feature's — it
  owns that section already)
- Team assemblies (7 files): rewrite `buses:` dict to new numbering. The 2 teams still
  using melodic sends (justin, morks) rename those sends to `inst_house`/`inst_stream` in
  `musicians:`; Jonas only has stale melodic bus declarations with no sends, so drop those
  lines too
- James's assembly references an undefined `stage_feed` bus at slot 8 — drop it, that
  slot becomes `monitor_4`
- Fix `main_on` default: channels should not route to mains unless explicitly opted in.
  Change the renderer default to `false`; handheld/headset/computer opt in via infra.
  **Verify, don't assume, the opt-in already exists** — `musicians/handheld.yaml` and
  `musicians/headset.yaml` currently set `main_2_on` (stream) but have no `main_on` at
  all; they only reach the house PA today via the Init.snap `true` default this fix is
  removing. Add `main_on: true` to both explicitly, or the pastor's mic goes silent in
  the house the moment this ships. Computer (ch39) already has an explicit
  `main: {1: {on: true}}` and needs no change
- Reverb-family sends (buses 9-12) should render `on: false` by default even when a
  team specifies a send level — level is pre-set, engagement is manual. Same
  `_apply_sends` pass as the monitor-threshold fix
- TDD: bus map and send-mode defaults are pure-function territory — test first

## Escalation Triggers

- If FX7's new home (bus 3, replacing its old bus-5 postins slot) looks wrong once
  you're looking at the reverb chain, pause — that's an audio decision, not a data move
- If mute-group or DCA slots removed from `mgrp:`/`dca:` don't cleanly revert to Init
  defaults (i.e. the renderer doesn't already support "no declaration = pass through"),
  pause — may need explicit Init-value writes instead
- Which buses count as "reverb sends" for the muted-by-default rule is unresolved —
  9-11 clearly do; whether `back_vox`/12 should also default muted is open. Pause and ask.
- If any team assembly has bus-12 content assuming the old 13-16 monitor range for
  send levels/tags, pause — check before blanket-renumbering

## Decisions
(populated during implementation)
