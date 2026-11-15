# Foundation Refactor - Scouting

## Problem
Before migrating buses and channels, several technical debts and implicit defaults need to be resolved to prevent regressions.

## Findings
- **F1**: Monitor bus routing logic (`bus >= 13`) is hardcoded in four places (`renderer.py` and `infrastructure.py`) [Operator].
- **F2**: `handheld` and `headset` channels currently rely on Init.snap's default `main_on: true` and lack explicit configuration [Operator].
- **F3**: Jonas's team assembly contains stale melodic bus declarations with no sends [Operator / bus-layout brief].
- **F4**: 11 team assemblies independently define the standard drum kit and piano; they must be audited for consistency before extraction [Operator / infra-channels brief].
