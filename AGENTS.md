# Snapwright — Agent Context

Snapwright generates Behringer Wing digital mixer snapshots from a YAML-based DSL.
It renders `.snap` files (JSON) that the Wing loads to configure channels, buses,
processing, routing, and control surface state for live sound at a church.

## Toolchain

- **Python 3.12+**, managed with **uv** (not pip, not conda, not `.venv/bin/...`)
- Tests: `uv run pytest -q`
- Lint: `uv run ruff check .`
- CLI: `uv run snapwright <command>` — run from the repo root; default paths are root-relative

Both tests and lint pass before presenting a diff. A failing test you didn't write is a
tripwire — flag it, don't normalize it.

## Workflow

This project uses the `coding-workflow` skill. Entry is `docs/CURRENT.md`; durable
architecture is `docs/architecture/README.md`. Feature directories under `docs/features/`
are scratch and are deleted once their work is signed off.

## Where things go

Decide where a file belongs before writing it. Nothing generated is written to the repo
root, `docs/`, or `/tmp`.

| What | Where | Tracked |
|---|---|---|
| DSL source (assemblies, musicians, overlays, infrastructure) | `data/dsl/` | yes |
| Reference snapshots from the desk (Base, Init, Sunday Starters, backups) | `data/reference/` | yes |
| Rendered snaps, ad hoc evolution reports, baselines, scratch | `output/` | no |
| Curated evolution sessions (intent, report, decisions) | `data/evolution/YYYY-MM-DD-<team>-<focus>/` | yes |
| Durable architecture and decision records | `docs/architecture/` | yes |
| In-flight feature work (scouting, bearings) | `docs/features/<name>/` | yes, until sign-off |
| One-off investigation scripts and their findings | `output/` — promote what's durable into a finding or `docs/architecture/` | no |

CLI defaults follow this table: `render` → `output/<team>.snap`, `analyze-evolution` →
`output/evolution-report.md`.
Pass `--output` to write elsewhere — an evolution session passes its session folder.

## Known Gotcha

PyYAML 1.1 parses `on:` as boolean `True`. Normalize with `type(k) is bool`, not `k == True`.
