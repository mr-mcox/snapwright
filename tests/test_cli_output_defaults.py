"""CLI commands write generated files under output/ unless --output says otherwise.

Generated files never land beside DSL source or in the current directory's root —
see AGENTS.md "Where things go".
"""

from pathlib import Path

from click.testing import CliRunner

from snapwright.cli import main

REPO = Path(__file__).resolve().parent.parent
JAMES_ASSEMBLY = REPO / "data/dsl/teams/james/assembly.yaml"
INIT_SNAP = REPO / "data/reference/Init.snap"
BASE_SNAP = REPO / "data/reference/Base.snap"


def test_render_defaults_to_output_dir(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(main, ["render", str(JAMES_ASSEMBLY)])

    assert result.exit_code == 0, result.output
    rendered = list((tmp_path / "output").glob("*.snap"))
    assert len(rendered) == 1, "render without --output must write into ./output/"


def test_analyze_evolution_defaults_to_output_dir(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(
        main, ["analyze-evolution", str(INIT_SNAP), str(BASE_SNAP)]
    )

    assert result.exit_code == 0, result.output
    assert (tmp_path / "output/evolution-report.md").exists(), (
        "analyze-evolution without --output must write ./output/evolution-report.md, "
        "not the current directory"
    )
