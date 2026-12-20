# Architecture

Snapwright renders Behringer Wing snapshots from a YAML DSL: Init.snap plus a console-wide
infrastructure layer, then a team assembly of musicians placed on channels. Rendered
snapshots are generated files that volunteers load on Sunday.

## Girders — changing one is an escalation
- **G1** Init.snap + firmware patches + `infrastructure.yaml` is the only render foundation → decisions D1 · `tests/test_infrastructure.py`
- **G2** Layers apply in order: infrastructure, infra-owned channels, team assembly → decisions D2 · `tests/test_infrastructure.py::TestInfraChannels`
- **G3** Each setting lives with what it varies with: infrastructure (all teams), musician (the person, incl. gain staging: preamp gain and trim), assembly (the team) → decisions D3 · `tests/test_stage_box_labels.py`
- **G4** Musician settings resolve: musician file → `inherits` overlays → `overrides` → `offsets` (levels only) → decisions D4 · no dedicated test
- **G5** Assembly = who / where / what they hear; placement is explicit except always-wired house sources guaranteed by infrastructure → decisions D5, D13 · no dedicated test
- **G6** The DSL states intent; omitted means off or default → decisions D6 · `tests/test_personal_mixer.py`
- **G7** The renderer owns every section it writes → decisions D7 · `tests/test_tags_ownership.py`
- **G8** Plain DSL names, translated only where an operator tunes them; blobs stay opaque → decisions D8, `dsl-vocabulary.md` · no dedicated test
- **G9** Render fidelity is 3 significant figures → decisions D9 · `tests/test_phase1_render.py::test_fader_within_tolerance`
- **G10** A processing-model switch rebuilds the block → decisions D10 · `tests/test_phase1_render.py::test_eq_model`
- **G11** Evolution compares against the nearest common ancestor; mixing decisions stay in `data/evolution/` → decisions D11 · no test
- **G12** A snapshot loads at unity: gain staging sets level, faders and source-to-stream at 0 dB, other destinations as offsets; any deviation is an explicit exception with a reason → decisions D12 · no dedicated test
- **G13** Every CLI render is traceable to committed inputs: muted/unrouted ch36 carries a Git-derived provenance key that uniquely resolves to a historical commit and assembly path → decisions D14 · `tests/test_provenance.py`, `tests/test_provenance_resolution.py`

## Volatile — expected to churn. Don't stabilize, don't abstract, don't build on it.
- **V1** Complexity levels and strategy profiles → open-questions O1
- **V2** Bus layout (which buses exist, their numbering) → current contract in `tests/test_infrastructure.py` and `tests/test_team_consolidation.py`
- **V3** Control surface and user layers (`ce_data.layer`, `ce_data.user`)
- **V4** Which channels infrastructure owns (kit and piano extraction in flight)
- **V5** Monitor levels and logic → open-questions O2
- **V6** Which sidecar blobs get modelled in the DSL → decisions D8

## Everything else is open space. Decide it, note it, move on.

## Contents
- `decisions.md` — D1–D14, the rationale and ruled-out alternative behind each girder
- `open-questions.md` — O1–O3, what's deliberately undecided
- `dsl-vocabulary.md` — which infrastructure params are translated, which stay Wing-native, and why
- `wing-snapshot-structure.md` — the Wing `.snap` JSON layout
- `wing-param-map.md` — all 267 params of a Wing input channel and which the DSL exposes
