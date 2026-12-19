---
name: open-questions
type: architecture
date: 2026-12-19
---

# Open Questions

Deliberately undecided. Each names what would settle it. Ids are stable.

### O1 · Complexity levels and strategies
Rendering beginner / standard / full views of the same team from one source. Leaning:
named profiles that bundle composable strategy flags (gates off, simpler EQ), kept in files
separate from assemblies, with single flags also usable ad hoc. The DSL shape must not get
in the way. **Settled by:** the first real request for a simplified render.

### O2 · Monitor intelligence
Monitor levels are explicit per team (D5). Balance depends on person, stage position and
room, which is too much to model now. **Settled by:** enough captured monitor data across
teams to see a pattern.

### O3 · Channel presets as a render target
Wing `.chn` channel presets alongside full snapshots, so one musician's channel can be
loaded onto any snapshot for an unplanned lineup change. Future work. **Settled by:** a
lineup change that a full re-render can't cover in time.
