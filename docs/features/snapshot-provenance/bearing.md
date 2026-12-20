---
feature: snapshot-provenance
type: bearing
date: 2026-12-19
commit: 5df29c4
branch: main
status: implementing
scouting: ./scouting.md
---

## Problem

Service-edited snapshots must be compared with the exact committed team baseline originally rendered, so recurring engineer adjustments can improve the DSL. Provenance should be automatic and somewhat foolproof within this GitHub-synced repository, without a manual publication archive. Terrain: [scouting.md](./scouting.md)

## Done When

- [ ] Every successful `snapwright render` reserves muted ch36 and stamps `#sw1-<13 base32 chars>` derived from the full HEAD commit and repository-relative assembly path.
      → tests prove different commits/paths produce different tags and repeated inputs reproduce one tag
- [ ] Rendering refuses uncommitted render-affecting inputs but permits unrelated documentation changes.
      → CLI tests cover dirty `data/dsl/`, `data/reference/Init.snap`, `snapwright/`, dependency metadata, and `docs/features/`
- [ ] Given a stamped service snapshot, the operator can uniquely recover its commit, assembly path, and reconstructed baseline from reachable local Git history.
      → integration test resolves a fixture across multiple commits and compares the baseline to its historical render
- [ ] Missing, malformed, unsupported-version, unknown, and ambiguous provenance fail visibly rather than selecting a baseline.
      → resolver tests cover every failure
- [ ] Evolution analysis can use the recovered baseline while ignoring the provenance carrier itself.
      → evolution test reports intentional service changes without reporting ch36 provenance
- [ ] Architecture records ch36's infrastructure ownership and the Git-derived provenance contract.
      → `docs/architecture/README.md` points to a durable decision and its contract tests

## Approach

- Keep Git awareness outside the pure DSL renderer: repository-aware render orchestration verifies HEAD/input cleanliness, derives provenance, and supplies it to rendering; direct renderer tests remain repository-independent. (→ scouting F24, F25, F29)
- Reserve ch36 as a muted, unrouted infrastructure metadata channel; its renderer-owned `tags` value is the sole v1 carrier. (→ scouting F5, F20)
- Encode `#sw1-` plus unpadded base32 of the first 64 digest bits over a domain-separated, unambiguous `(full commit SHA, repository-relative assembly path)` encoding. (→ scouting F16, F28)
- Resolve by enumerating reachable historical commit/path candidates and requiring one key match; only that candidate is reconstructed and handed to the existing evolution pipeline. (→ scouting F22, F23, F30)
- Keep a disposable, incrementally updated lookup cache under `output/`; Git history is authoritative and a cache rebuild is equivalent. (→ scouting F26, F31)
- Preserve G7 ownership: provenance is intentionally generated state, not a hand-edited tag to merge, and evolution excludes the carrier from audio intent. (→ architecture G7; scouting F5, F9)

## Not Doing

- A generated-snapshot archive, database, or publication workflow — Git history is the baseline store. (→ scouting F24–F26)
- Cross-repository or multi-user lookup services — repository-local operation is sufficient. (→ scouting F26)
- Recovering deleted or unreachable Git history — GitHub sync is the durability boundary.
- Claiming physical-console validation — Wing Edit 3.3.1 is the current evidence. (→ scouting F16, F19)

## Testing

Test-first by default. Exempt:
- Nothing.

## Recalibrate When

- A historical candidate cannot be rendered reproducibly from its committed inputs, stop.
- More than one commit/path candidate matches a 64-bit key, stop rather than choosing.
- A physical Wing load-save removes or mutates the carrier, stop. (→ scouting F19)
- Reserving ch36 affects audio, routing, control-surface state, or team placement, stop.

## Agreed

- Reserve and mute ch36 permanently, not Computer ch39 or Talkback ch40 — provenance stays isolated from operational channels. (→ scouting F20)
- Use Git-derived identity and historical lookup, not a snapshot archive or reversibly packed identifier — the resolver makes recovery routine. (→ scouting F28, F30)
- Reject dirty render-affecting inputs, but do not let unrelated documentation block rendering — traceability without requiring a globally clean worktree. (→ scouting F29)
