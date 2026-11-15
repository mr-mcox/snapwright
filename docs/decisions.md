# Decisions

### 2026-03-06 — Monitor sends belong in the monitors: section, not musician entry sends
**Decision**: Musician entry `sends:` is for submix/FX buses only. Monitor levels always live in the assembly `monitors:` section, regardless of whether canonical musician-file defaults exist yet. Both James and Priscilla now follow this pattern.
**Rationale**: Two mechanisms for the same data creates maintenance confusion. The `monitors:` section preserves the monitor operator's view ("who hears what"). When canonical defaults eventually land in musician files, `monitors:` becomes sparse offsets and the intent is immediately legible.
**Category**: escalated → decided

### 2026-03-06 — Bus consolidation (4 → 2 instrument buses) caught double-routing bug
**Decision**: Collapsed rhythm_house/stream + melodic_house/stream into inst_house/inst_stream. Piano was routing to all four buses, doubling itself in the FOH outputs.
**Rationale**: The vocabulary change forced an explicit routing decision. The bug was invisible when four buses existed because the send levels looked "reasonable" individually. Sparsity as signal: fewer named buses means accidental sends stand out.
**Category**: escalated → decided

### 2026-03-06 — Generic musician files; team-specific processing in assembly overrides
**Decision**: Musician files capture what is canonical about an instrument across all teams (e.g. flute SOUL EQ). Team-specific processing (James flute LA dynamics + PSE gate vs Priscilla flute no dynamics) lives in the assembly `overrides:` block. Validated by test asserting EQ is byte-identical between teams.
**Rationale**: Improvements to a musician's core sound propagate to all teams automatically. Team deviations are explicit and visible as assembly-level overrides, not buried in diverging musician files.
**Category**: escalated → decided

### 2026-03-06 — Mute state is assembly-level, not musician-level
**Decision**: `mute:` should not be set in musician files unless the channel is categorically always muted (e.g. area-mic.yaml). Spare mics (handheld, headset) have different active states per team and must be set in the assembly.
**Rationale**: James team unmutes handheld/headset; Priscilla team leaves them muted (spares). A musician-file mute would bleed across all teams incorrectly. Same logic applies to fader and trim — assembly context determines active levels.
**Category**: autonomous

### 2026-03-06 — Two-team pressure test produced three concrete architecture corrections
**Learning**: Building Priscilla as Phase 1.5 immediately revealed: (1) piano double-routing bug from 4-bus structure, (2) mute state ownership ambiguity, (3) monitor send placement inconsistency. The value of the second team was architectural validation, not just coverage.
**Implication**: Each new team should be built against a clean reference snap and diff-tested before merging. The diff is the signal.
**Category**: learning

### 2026-03-06 — YAML 1.1 bool-key fix via strict type check
**Decision**: PyYAML parses `on:` as a boolean dict key (`True`). Fixed by post-processing loaded dicts with `type(k) is bool` check (not `k == True`, which would wrongly match integer 1 due to Python's `True == 1`).
**Rationale**: Avoids dependency on ruamel.yaml or changing DSL field names. Strict type check is the minimal correct fix.
**Category**: autonomous

### 2026-03-06 — EQ/dynamics/gate dict rebuild on model switch
**Decision**: When the DSL specifies a model different from the Wing default (STD/COMP/GATE), the renderer rebuilds the entire dict from scratch rather than patching over Base.snap defaults. Matches Wing's own behaviour — switching models drops the previous model's params from JSON.
**Rationale**: Leaving old-model params in place produced spurious diff items (e.g. STD EQ bands appearing in SOUL EQ channels).
**Category**: autonomous

### 2026-03-06 — EQ/dynamics/gate extra fields pass-through for non-standard models
**Decision**: EqConfig, DynamicsConfig, GateConfig use Pydantic `extra='allow'`. Non-standard Wing model params (SOUL lf/lg/lmf, LA ingain/peak, PSE depth, RIDE tgt/spd, etc.) are written as extra fields in YAML and pass through directly to Wing JSON.
**Rationale**: Wing has 10+ EQ models and 6+ dynamics models with incompatible param structures. Typed fields for each would be premature. Pass-through handles them correctly with minimal schema surface area.
**Category**: autonomous

### 2026-03-06 — Omit -144dB monitor sends from assembly
**Decision**: The assembly monitors section only lists sends that are actively ON. -144dB level sends (Wing's silence value) are omitted — they render as off by default.
**Rationale**: Listing -144 sends as on=True contradicts the reference snapshots where those sends are off. Omitting them keeps the DSL expressive of intent, not Wing internals.
**Category**: autonomous

### 2026-03-06 — Phase 1 diff baseline: 112 items, ~70 float precision
**Decision**: Accept the current diff baseline as Phase 1 validation passing. ~70 of 112 diff items are Wing float quantization within 3-sig-fig tolerance. Remaining ~30 are metadata (ptap, tags, led) and detailed routing (preins, peq, dynsc) deferred to later phases.
**Rationale**: Core processing (EQ, dynamics, gate), channel sends, monitor sends, faders, and inputs all match the reference. The outstanding diffs are below the threshold of audible impact.
**Category**: autonomous

### 2026-03-06 — DSL three-section assembly structure
**Decision**: Assembly files have three clear sections: *who they are* (musicians + inheritance + offsets/overrides), *where they sit* (channels + inputs + buses), *what they hear* (monitors). Musicians are named, configured, then assigned to channels separately.
**Rationale**: Separating identity from physical placement means the same musician config works across teams at different channel positions. Mirrors how Matthew thinks about it — people first, desk layout second.
**Category**: escalated

### 2026-03-06 — Kustomize-style ordered overlays for inheritance
**Decision**: `inherits` is an ordered list. Each entry deep-merges over the previous, last writer wins. Inline `overrides` mask everything. `offsets` are additive on top of the fully resolved result. Linear stack, no diamond inheritance.
**Rationale**: Solves positional reuse (e.g., `near-drums.yaml` applied to multiple musicians) without complex merge logic. Kustomize has proven the mental model.
**Category**: escalated

### 2026-03-06 — Offsets are level-only, overrides are absolute
**Decision**: `offsets` section is for level-type parameters only (fader, gain, send levels) — always relative, always dB. `overrides` section is always absolute value replacement. Two separate sections, no ambiguity.
**Rationale**: You nudge levels but you set thresholds/frequencies/ratios. Mixing relative and absolute in the same block creates type ambiguity. Separate sections make intent obvious.
**Category**: escalated

### 2026-03-06 — Assembly variants for team variations
**Decision**: When a team has different configurations (e.g., Jen on piano vs guitar), create multiple assembly files that render to multiple snapshots. Volunteer loads the appropriate one.
**Rationale**: Simpler than runtime switching. Regenerating weekly isn't practical; having 3-4 pre-built variants per team is.
**Category**: escalated

### 2026-03-06 — Channel presets as future output format
**Decision**: Note channel presets (Wing `.chn` format) as a future render target alongside full snapshots. Not Phase 1 scope.
**Rationale**: Enables ad-hoc reuse — import Jen's vocal preset onto any snapshot without regenerating. Useful for unplanned team changes.
**Category**: escalated

### 2026-03-06 — Monitors explicit in assembly, intelligence deferred
**Decision**: Monitor send levels are explicit per-team in the assembly. No position-awareness logic or musician-driven monitor preferences in Phase 1.
**Rationale**: Monitor balance depends on person + stage position + room acoustics. Too complex to model now. Capture data, use LLM intelligence later.
**Category**: escalated

### 2026-03-06 — Complexity levels shape-compatible but deferred to Phase 3
**Decision**: DSL structure should not fight complexity levels (intro/easy/standard/full rendering from same source), but implementation is Phase 3. Phase 1 renders one complexity level per assembly.
**Rationale**: Real use case (volunteer skill progression), but routing topology changes are significant work. Keep the interface clean now, build later.
**Category**: escalated

### 2025-03-05 — Reference snapshots: copy subset, not full backup
**Decision**: Copied Base.snap + 6 Sunday Starters (James, Priscilla, Levin, Morks, Jen, Kana) into `data/reference/`. Not the full 125-snapshot backup.
**Rationale**: These cover the active team snapshots and enough variety for structural analysis. Full backup is 40MB+ of historical snapshots we don't need in the repo.
**Category**: autonomous

### 2025-03-05 — Python 3.12+, standard tooling
**Decision**: Target Python 3.12+. Pydantic for schema, Click for CLI, PyYAML for DSL, deepdiff for comparisons.
**Rationale**: Matches existing project conventions (logseq-navigator). Pydantic is specified in the project brief for schema validation.
**Category**: autonomous

### 2026-03-06 — Steel thread uses throwaway channel-frame DSL
**Decision**: Phase 0 DSL works in channel-frame (explicit `channel: 1`) to prove round-trip. The instrument-frame DSL (musician configs, templates, inheritance) gets designed in Phase 1 once we understand what the renderer needs.
**Rationale**: Need to validate Wing JSON tooling and tolerances before designing the abstraction layer; channel-frame is honest scaffolding, not premature architecture.
**Category**: autonomous

### 2026-03-06 — DSL naming conventions: short standard audio terms
**Decision**: Use short standard names (`hpf`, `freq`, `gain`, `threshold`) rather than Wing's internal abbreviations (`lc`, `f`, `g`, `thr`) or fully spelled out (`high_pass_filter_frequency`).
**Rationale**: Readable to audio engineers without being verbose; Wing abbreviations are cryptic.
**Category**: autonomous

### 2026-03-06 — Send omission means off
**Decision**: DSL only lists active sends. Omitted sends render to `on=false, lvl=-144, mode=POST`.
**Rationale**: 24 sends per channel, typically 1-3 active — explicit listing of all sends would be noise.
**Category**: autonomous

### 2026-03-06 — Input source uses explicit group label
**Decision**: Input source expressed as `source: stage-box, input: 2` rather than compact `A2` or inferred group.
**Rationale**: Only one card installed but other source types exist (local, talkback). Explicit group avoids inference ambiguity.
**Category**: autonomous

### 2026-03-06 — Always-default params omitted from DSL, hardcoded in renderer
**Decision**: Params like `solosafe`, `mon`, `clink`, `proc`, `tapwid`, `phase_invert`, `delay`, `eq_mix` stay out of the DSL and get Wing defaults in the renderer.
**Rationale**: These are never tweaked across any reference snapshots; DSL should express intent, not echo defaults.
**Category**: autonomous

### 2026-03-06 — Round-trip tolerance: 3 significant figures
**Decision**: Rendered values match target if they agree to 3 significant figures. Wing stores DSL values with its own float quantization (e.g. `177.0` → `176.972168`, `1.0` Q → `0.997970223`); these are within tolerance.
**Rationale**: 3 sig figs is finer than any audible distinction on this desk; covers all Wing float quantization observed in practice.
**Category**: escalated

### 2026-03-06 — Wing Q quantization treated as noise
**Decision**: DSL authors write round Q values (e.g. `q: 1.0`); renderer stores them as-is; Wing's internal Q encoding (0.997970223 for "1.0") is accepted as noise under the 3 sig fig rule. No Q scale encoding in renderer.
**Rationale**: 0.2% error on Q is inaudible; encoding Wing's internal scale is premature complexity for Phase 0.
**Category**: escalated

### 2026-03-06 — Physical layout explicit through Phase 2, resolver needed in Phase 3
**Decision**: Phase 1-2 use explicit physical assignments in assembly files. Phase 3 (complexity levels) is where a layout resolver gets built if needed.
**Rationale**: Different complexity levels may need different channel counts and routing topologies, which is the first case where the system needs to make assignment decisions.
**Category**: autonomous

### 2026-03-07 — Evolution analysis session folder structure
**Decision**: Each evolution analysis session gets its own folder at `data/evolution/YYYY-MM-DD-<team>-<focus>/` containing `intent.md`, `report.md`, and `decisions.md`. Mixing decisions (fader levels, EQ values, routing) go in the session folder, not in this file.
**Rationale**: Separates mixing domain decisions from system architecture decisions. Session folders accumulate as queryable history and serve as handoff artifacts between sessions.
**Category**: autonomous

### 2026-03-07 — Evolution baseline strategy: nearest common ancestor
**Decision**: Single-team temporal analysis uses the rendered DSL output (or a saved Sunday Starter snap) as baseline. Cross-team instrument analysis uses `data/reference/Base.snap`. In both cases the baseline is the nearest common ancestor — the intended or factory state the analysis diverges from.
**Rationale**: Rendered DSL as baseline closes the feedback loop: as patterns get promoted back into the DSL, the rendered output converges with reality and diffs naturally shrink. Base.snap for cross-team gives a neutral common ancestor.
**Category**: autonomous

### 2026-03-07 — Prototype-then-TDD as explicit development pattern
**Decision**: Exploratory code within a phase is written as prototype (structure secondary, goal is learning). Once the domain model stabilises and the code becomes load-bearing, start fresh with TDD — tests define the contract, prototype is reference material only, not foundation.
**Rationale**: Phase 2 evolution module validated this pattern: prototype surfaced edge cases and natural seams; TDD rewrite produced cleaner structure (significance as first-class concept, pure translate function) that the prototype had tangled.
**Category**: autonomous

### 2026-03-08 — Transition from sequential phases to feature-driven development
**Decision**: Post-Phase 2, the project moves from linear phases (snapwright-workflow) to independent feature work with agent briefs (coding-workflow). Features are decomposed with light dependencies and can be worked in parallel sessions.
**Rationale**: The domain is understood (Phases 0-2 established Wing JSON, DSL, renderer). The remaining work (bus naming, tags, DCAs, mgrps, custom views, strategy overlays) is naturally parallel. Five investigations mapped all gaps. Sequential phases would serialize independent work unnecessarily.
**Category**: escalated

### 2026-03-08 — Clean break over backwards compatibility for Base.snap
**Decision**: Rebuild Base.snap from Init.snap with only intentional configuration. The renderer will progressively own more of the snapshot (buses, DCAs, mgrps, tags, labels) rather than passing through stale Base.snap values. Every diff from Init should have a documented purpose.
**Rationale**: Accumulated debris (phantom DCAs, broken mute groups, stale names, mystery channels) causes real problems. Backwards compatibility with the current messy state provides no value — snapshots are generated artifacts, not precious state.
**Category**: escalated

### 2026-03-08 — Strategy composability: named profiles over strategy flags
**Decision**: Complexity levels delivered as named profiles (`snapwright render james --strategy beginner`) that are bundles of composable strategy flags. Individual flags also available for ad-hoc composition. Strategy config files separate from team assembly files — rendering takes both as inputs.
**Rationale**: Modular strategies ("turn gates off for Filbert", "simplify EQ for Naomi") are more useful than rigid tiers. Named profiles provide convenience; individual flags provide flexibility. Separation from assembly keeps team config clean.
**Category**: escalated

### 2026-03-08 — Bus architecture: consolidate to single instrument bus pair
**Decision**: Splitting instruments into melodic vs rhythm buses (4 buses) is unnecessary complexity for 90% of engineers/teams. Consolidate to a single instrument house/stream pair. Buses 4-5 (Melodic/House, Melodic/Stream) are no longer carrying signal and can be cleared. Buses 7-8 have no assignment and can be cleared. Leave blank slots for fader bank alignment (scrolling in groups of 4).
**Rationale**: Only the largest groups with highly skilled engineers benefit from the melodic/rhythm split. Simplification serves the Phase 3 goal of making snapshots accessible to varying skill levels.
**Category**: escalated

### 2026-03-08 — Phase 1 renderer: extend, don't rewrite
**Decision**: The Phase 1 renderer (73 tests, all passing) is solid enough to extend for new features. No TDD rewrite needed. New sections (buses, DCAs, mgrps, ce_data) will be added with TDD from day one since the domain is now documented.
**Rationale**: Investigation D confirmed clean pipeline structure, correct model-switching, declarative send system. Architecture supports additive extension without surgery.
**Category**: autonomous

### 2026-03-08 — Two-layer DSL: Init.snap + infrastructure.yaml replaces opaque Base.snap
**Decision**: Replace Base.snap as the rendering foundation with Init.snap (factory reset, never modified) + an infrastructure.yaml layer that explicitly declares every change from factory. Base.snap retained as historical reference only. The infrastructure layer is transparent YAML — auditable, version-controlled, evolvable.
**Rationale**: Base.snap accumulated undocumented debris (phantom DCAs, stale names, mystery channels, accidental fader bumps). An opaque binary foundation hides bugs and prevents pi-assisted modifications. With Init as the base, every non-factory parameter has a documented purpose. Infrastructure components (oscillator, personal mixer layout, headset EQ, monitor config) can evolve incrementally without fear of hidden interactions.
**Category**: escalated

### 2026-03-08 — Personal mixer routing is team-specific DSL concern
**Decision**: User Signal assignments (which musician feeds which personal mixer channel) belong in the team assembly. AES50 A.33-48 output routing (which slots carry USR vs MTX signals) and matrix bus names/stems are infrastructure. The assembly maps logical musician names to USR slots; the renderer resolves to physical channel numbers.
**Rationale**: USR source assignments change per team (Lead 1 = Priscilla in James's team, CH 27 in Priscilla's team) and are easily forgotten when lineup changes. The output routing structure is identical across all configured teams. This split matches the existing infrastructure-vs-team pattern.
**Category**: escalated
### 2026-03-12 — Infra-owned channels render as a pre-pass, not pass-through
**Decision**: Infrastructure channels (starting with handheld/headset, extended by later features) are rendered from their musician templates *before* team assembly runs. The assembly renderer starts each channel from the post-infra `ae_data.ch` state rather than raw Init.snap `channel_defaults`, so infra config persists as the base for team overrides.
**Rationale**: Config that's constant across all teams (EQ, dynamics, routing for house mics) belongs at the infrastructure layer, not duplicated or forgotten in each team assembly. This established the pattern later features (kit/piano channels) extend.
**Category**: escalated

### 2026-03-12 — Opaque sidecar files for high-relationship Wing config blobs
**Decision**: Wing JSON with many implicit internal relationships (e.g. `ce_data.user` bank content) is extracted verbatim from a reference snapshot into sidecar files (`data/dsl/user_banks/*.json`) rather than modeled field-by-field in DSL YAML. The renderer loads and places these opaquely.
**Rationale**: Full modeling is high-effort with no near-term benefit when the content doesn't vary by team. Sidecar files stay readable, are regenerable from any reference snap, and can be modeled incrementally later if a real need appears. Same pattern as FX preset blobs.
**Category**: autonomous
