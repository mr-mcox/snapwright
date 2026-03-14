## Decisions

### 2026-03-12 — Schema-agnostic tree walker, not schema-aware normalization

**Context**: Two approaches for identifying which values to normalize — walk the
parsed YAML tree by key name, or parse through the DSL schema (Pydantic models)
and normalize typed fields.

**Choice**: Key-name tree walker.

**Alternatives considered**: Schema-aware — instantiate the Pydantic models, walk
typed fields, round where the field type is `float` and the field name is in a
normalizable category. More precise about what's a DSL field vs. a passthrough.

**Rationale**: The schema-aware path would require importing and instantiating every
schema variant (InstrumentLayer, MusicianEntry, AssemblyDef, infrastructure schema)
and would break if a new field was added before schema was updated. The key-name
approach handles all current file types uniformly and correctly handles
infrastructure.yaml which has no Pydantic schema. Simpler, more resilient to schema
evolution, same correctness for the fields we care about.

---

### 2026-03-12 — SOUL/PULSAR band-position keys excluded from frequency rule

**Context**: `lmf`, `hmf`, `lf`, `hf` were initially included in `_FREQ_KEYS` since
they appear in EQ config blocks. During implementation, noticed these are unitless
band-position indices on a 1–8 scale (Wing SOUL/PULSAR model param), not Hz values.
Applying 5 Hz quantization would round `lmf: 5.7 → 5.0` — numerically plausible but
semantically wrong, and would destroy real calibration data.

**Choice**: Removed from `_FREQ_KEYS`. They pass through unchanged.

**Alternatives considered**: Keep and accept coarse rounding (these params are
knob-position-ish). Rejected — they're Wing-native passthrough params, the brief's
"EQ frequency" clause was about parametric band Hz values, and there's no value in
touching them.

---

### 2026-03-12 — Send levels in musician/assembly files pass through unchanged

**Context**: Musician and assembly files have `sends: {bus_name: float}` where the
key is a logical bus name (e.g. `vocals`, `drums`). These are send level values and
would nominally fall under the "levels → 1.0 dB" rule.

**Choice**: They pass through unchanged. The tree walker matches by key name; since
the key is a bus name (not `fdr`, `fader`, or `lvl`), no rule fires.

**Rationale**: This is correct behaviour. Send levels in the DSL use arbitrary bus
name keys. The brief's "levels" rule targets fields with known structural key names.
Monitor send values like `5.26`, `5.83` are intentionally precise; collapsing them
to integer dB was identified as an escalation risk in the brief. The pass-through
is the safe default — if send normalization is wanted later, it requires an explicit
policy on which send contexts are noise vs. intent.
