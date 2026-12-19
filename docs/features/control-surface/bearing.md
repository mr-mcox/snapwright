---
feature: control-surface
name: control-surface
type: bearing
date: 2026-12-19
commit: 2469cf7
branch: main
status: orienting
scouting: ./scouting.md
---

## Problem

Snapshots should open in a novice-safe view with silent spatial FX, while giving skilled operators a ready-made User 1 layout for adding depth without configuring the console. The legacy brief predates the canonical bus layout and assigns team-varying controls to infrastructure. Terrain: [scouting.md](./scouting.md)

## Done When

- [ ] Every retained team renders buses 9–11 unmuted and every declared send to those buses at `-144`.
      → `tests/test_team_consolidation.py`
- [ ] Left User 1 contains sends from unmuted assembly channels: vocals in strips 1–8, instruments in strips 9–24, grouped by channel and ordered delay/slap, medium, then long.
      → `tests/test_control_surface.py`
- [ ] Left opens on CH13–24, center on BUSES, and right on its existing User 1 bank.
      → `tests/test_control_surface.py`
- [ ] Only the monitor and DCA/FX custom-control banks are active; their opaque contents remain unchanged.
      → `tests/test_control_surface.py`
- [ ] The full suite and lint pass.
      → `uv run pytest -q && uv run ruff check .`

## Approach

- Team-varying left User 1 is owned by assembly rendering; infrastructure retains startup selection, the fixed right User 1, and opaque custom-control banks. (→ scouting F8, F9, F11, F24)
- Declaring a spatial-FX send expresses available control, while its rendered startup level is always `-144`; the corresponding bus remains unmuted. (→ scouting F21, F23)
- Left User 1 is written as a complete 24-strip bank, with OFF entries for unused positions. (→ scouting F10, F15, F16)
- The layout uses the existing channel ranges as its grouping boundary and the canonical physical buses as its depth order; no classification or layout DSL is added. (→ scouting F6, F19, F20)

## Not Doing

- Programmatic modelling of `ce_data.user` sidecar contents — they remain opaque Wing data under D8.
- Strategy-based or operator-selectable layouts — control-surface behavior remains volatile under V3.
- Persisting preferred live spatial-FX levels — snapshots intentionally start those sends silent.

## Testing

Test-first by default. Exempt:
- Nothing.

## Recalibrate When

- More than eight vocal-send controls or sixteen instrument-send controls are required, stop.
- A spatial-FX control cannot be derived from assembly channel placement and declared sends, stop.
- Wing requires a send above `-144` for a `SENDS` control to operate, stop.
- Implementing this requires modelling or mutating opaque custom-control bank internals, stop.

## Agreed

- Include delay/slap, medium reverb, and long reverb for unmuted channels, not muted channels or a subset of the three. (→ scouting F13)
- Open the left surface on CH13–24, not User 1, because User 1 is the advanced workflow. (→ scouting F14)
- Keep spatial-FX buses unmuted but start every declared source send at `-144`, not at its previously authored level. (→ scouting F23)
- Group vocals in strips 1–8 and instruments in strips 9–24, keeping one musician’s controls adjacent. (→ scouting F15, F16)
