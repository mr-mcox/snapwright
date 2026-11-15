---
feature: foundation-refactor
date: 2026-09-27
commit: HEAD
branch: main
status: orienting
read-when: "starting implementation — this is step 1 of the consolidation sequence"
---

## Problem

Before migrating buses and extracting infrastructure channels, we need a stable foundation. Resolving implicit defaults, hardcoded constants, and stale configuration now ensures the upcoming migrations are safe, purely structural, and don't introduce regressions.

## Approach

- **Extract monitor constant**: Replace hardcoded `bus >= 13` checks with a single `MONITOR_BUS_NUMBERS` constant/set across the codebase (F1).
- **Pre-patch mains**: Add `main_on: true` to `musicians/handheld.yaml` and `musicians/headset.yaml` so they survive the upcoming default flip (F2).
- **Prune dead config**: Remove stale melodic buses from Jonas's assembly (F3).
- **Audit base channels**: Ensure drum and piano definitions across 11 team assemblies are normalized in channel slots and base processing to allow a clean, line-deletion extraction later (F4).

## Not Doing

- Changing any actual bus routing or rendering behavior.
- Flipping the global `main_on` default (deferred to `bus-layout`).
- Extracting the drum/piano channels to infrastructure (deferred to `infra-channels`).

## Done When

- A single constant governs monitor bus identification in `renderer.py` and `infrastructure.py`.
- Jonas's assembly has no unused melodic buses.
- `handheld.yaml` and `headset.yaml` explicitly declare `main_on: true`.
- Drum and piano configurations are identical in their base declarations across all team assemblies.
