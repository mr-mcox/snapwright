---
name: decisions
type: architecture
date: 2026-12-19
---

# Decisions

Durable forks, with what each rules out. Ids are stable: never renumbered or reused. A
decision that changes is superseded by a new entry, not edited. Mixing decisions (levels,
EQ values for a team) never go here; they live in `data/evolution/` sessions (D11).

### D1 · Init.snap plus infrastructure.yaml is the only render foundation
Every render starts from Init.snap (factory reset, never modified), then firmware patches,
then `data/dsl/infrastructure.yaml`, which declares each intentional change from factory.
**Rules out** rendering on top of Base.snap, which built up undocumented debris (phantom
DCAs, stale names, mystery channels). Base.snap stays in `data/reference/` as history only.
Every non-factory value has a documented purpose.

### D2 · Layers apply in a fixed order: infrastructure, infra-owned channels, team
Infra-owned channels (handheld, headset so far) are rendered from their musician files
before the team assembly runs. Each assembly channel starts from that post-infrastructure
state, not from raw Init defaults, so infrastructure config is the base for team changes.
**Rules out** duplicating constant config in every assembly, and team renders silently
dropping infrastructure config.

### D3 · Each setting lives with whatever it varies with
- **Infrastructure** — constant across all teams: console routing, personal-mixer output
  topology, house-mic processing, bus structure.
- **Musician file** — follows the person, whichever team they play in: canonical processing
  (e.g. flute SOUL EQ) and **gain staging (preamp gain and trim)**, because a musician sings
  or plays at a similar level every week. Infrastructure-owned sources (mains, talkback)
  keep their gain staging in `infrastructure.yaml`.
- **Assembly** — depends on the team: mute state (spare mics are live on one team, muted on
  another), channel placement, monitor levels, personal-mixer source assignments, and any
  fader exception to unity (D12).

**Rules out** a musician-file mute or fader bleeding across teams, and gain staging being set
per input slot or per team. Team-specific processing goes in assembly `overrides:`, so improvements to a
musician's core sound reach every team.

### D4 · Musician settings resolve in a fixed order
1. The musician file.
2. `inherits:` overlays, as an ordered list: each deep-merges over the last, last writer
   wins. Linear only, no diamond inheritance (the Kustomize model).
3. `overrides:` replace values outright.
4. `offsets:` adjust levels only (fader, gain, send levels), always relative, in dB.

**Rules out** mixing relative and absolute values in one block, and merge logic beyond a
linear stack.

### D5 · An assembly has three sections, and placement is explicit
*Who they are* (musicians, inheritance, offsets, overrides), *where they sit* (channels,
inputs, buses), *what they hear* (monitors). Identity is separate from physical placement,
so one musician config works at any channel. Channel numbers are written by hand
(`kick: { channel: 1 }`). Monitor levels live only in `monitors:`, never in a musician's
`sends:`. **Rules out** a layout resolver until something needs one, and two mechanisms for
monitor levels.

### D6 · The DSL states intent; what's left out is off or default
Only active sends are listed; an omitted send renders off (`on=false, lvl=-144`). Params
never changed in any reference snapshot (`solosafe`, `clink`, `tapwid`, phase invert, ...)
are kept out of the DSL and given Wing defaults by the renderer. An omitted personal-mixer
label leaves that slot off. **Rules out** echoing Wing defaults in DSL files.

### D7 · The renderer owns every section it writes
Snapshots are generated files. A section the renderer writes (tags, bus names, DCAs, mute
groups, ...) is written completely, not patched around hand-edited values. **Rules out**
backward compatibility with hand-edited snapshot state.

### D8 · DSL vocabulary is plain audio terms, translated by the renderer
Short standard names (`hpf`, `freq`, `gain`, `threshold`), not Wing abbreviations (`lc`,
`f`, `thr`) or long spellings. A parameter is translated only if an operator would adjust it
after a service; set-once data stays Wing-native, and Wing config with many internal links
(`ce_data.user` banks, FX preset blobs) is copied verbatim into sidecar files
(`data/dsl/user_banks/`). Detail: `dsl-vocabulary.md`. **Rules out** translating speculatively
and modelling high-relationship blobs field by field before there's a need.

### D9 · Render fidelity is 3 significant figures
A rendered value matches if it agrees with the target to 3 significant figures. Wing's own
float quantization (`177.0` stored as `176.972168`, Q `1.0` as `0.997970223`) is noise.
**Rules out** encoding Wing's internal scales in the renderer.

### D10 · Switching a processing model rebuilds the block
When the DSL names an EQ, dynamics or gate model other than Wing's default, the renderer
rebuilds that dict from scratch, as Wing itself does. Non-standard model params pass through
via Pydantic `extra='allow'`. **Rules out** leaving old-model params behind, and typed
fields for each of Wing's 10+ EQ and 6+ dynamics models.

### D11 · Evolution analysis compares against the nearest common ancestor
Single-team analysis uses that team's rendered DSL (or a saved Sunday Starter) as baseline;
cross-team analysis uses Base.snap. Each session is a folder under
`data/evolution/YYYY-MM-DD-<team>-<focus>/` holding its own intent, report and mixing
decisions. **Rules out** mixing decisions in this file.

### D12 · A snapshot loads at unity; stream is the reference path
A snapshot is a clean starting point. Gain staging (preamp gain and trim, D3) sets each
source's reference level. Channel faders load at unity, so during a service the fader is
only for balancing each song, with room to move either way. Source-to-stream routing stays
at unity, which makes stream the reference path; house and every other destination is
written as an offset from it.

A fader or route may sit away from unity when that is a deliberate mix choice. Such an
exception is explicit, and its reason is a YAML comment beside the value — where whoever
changes it will read it. It is never how a source's level is set. No separate register of
exceptions: it would drift from the values it describes. If unexplained exceptions build
up, the reason becomes a field the loader can check.

**Rules out** gain staging with faders or sends, carrying captured live-mix levels into a
snapshot, and an unexplained deviation from unity.

### D13 · Always-wired house sources are present in every snapshot
The standard drum kit, house piano, and bass are permanently patched stage sources. Infrastructure
owns their canonical source configuration and guarantees that every rendered snapshot contains them,
even when the anticipated lineup omits them. An omitted source starts muted at unity with its canonical
routing ready; a team may activate it and provide team-varying identity, mute, routing, monitor, and
personal-mixer deltas.

This is the narrow exception to D5's assembly-owned placement. Current fixed channel positions are an
implementation choice, not an architectural commitment; they may move without superseding this
decision as long as the sources remain present. **Rules out** snapshots where a team requests an
already-wired kit, piano, or bass and finds that no configured channel exists.


### D14 · Rendered snapshots carry their committed Git baseline

Every successful CLI render requires clean render-affecting inputs and writes
`#sw1-<13 base32 characters>` to ch36. The payload is the first 64 bits of a
domain-separated SHA-256 digest over the full commit SHA and repository-relative assembly
path. Ch36 is permanently reserved as an infrastructure-owned, muted, fully unrouted
metadata carrier; its tag is renderer-owned state under D7.

Resolution enumerates reachable Git commit/path candidates, requires exactly one match, and
uses that historical checkout to render the comparison baseline. A disposable index under
`output/` may cache the mapping, but Git history remains authoritative. Dirty checks cover
`data/dsl/`, `data/reference/Init.snap`, `snapwright/`, `pyproject.toml`, and `uv.lock`;
unrelated documentation does not block a render.

**Rules out** manual publication records, generated snapshot archives, treating the edited
returned file as its own baseline, guessing on missing or ambiguous keys, and using an
operational audio channel as metadata storage. Wing Edit 3.3.1 preserves the carrier; a
physical-console round trip remains an explicit validation gap.
