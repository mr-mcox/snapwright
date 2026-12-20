"""CLI commands write generated files under output/ unless --output says otherwise.

Generated files never land beside DSL source or in the current directory's root —
see AGENTS.md "Where things go".
"""

import json
from pathlib import Path

from click.testing import CliRunner

from snapwright.cli import main

REPO = Path(__file__).resolve().parent.parent
JAMES_ASSEMBLY = REPO / "data/dsl/teams/james/assembly.yaml"
INIT_SNAP = REPO / "data/reference/Init.snap"
BASE_SNAP = REPO / "data/reference/Base.snap"


def test_render_defaults_to_output_dir(tmp_path, monkeypatch):
    tag = "#sw1-AIVMPKS63JMJK"
    monkeypatch.setattr("snapwright.cli.provenance_for_render", lambda _: tag)
    monkeypatch.chdir(tmp_path)
    result = CliRunner().invoke(main, ["render", str(JAMES_ASSEMBLY)])

    assert result.exit_code == 0, result.output
    rendered = list((tmp_path / "output").glob("*.snap"))
    assert len(rendered) == 1, "render without --output must write into ./output/"
    assert json.loads(rendered[0].read_text())["ae_data"]["ch"]["36"]["tags"] == tag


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


def test_recover_baseline_defaults_to_output_dir(tmp_path, monkeypatch):
    returned = tmp_path / "returned.snap"
    returned.write_text("{}")
    match = type(
        "Match",
        (),
        {"commit": "a" * 40, "assembly_path": "data/dsl/teams/james/assembly.yaml"},
    )()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        "snapwright.cli.resolve_snapshot_provenance", lambda *_: match
    )

    def reconstruct(_match, _repo, output):
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text("baseline")
        return output

    monkeypatch.setattr("snapwright.cli.reconstruct_baseline", reconstruct)
    result = CliRunner().invoke(main, ["recover-baseline", str(returned)])

    assert result.exit_code == 0, result.output
    assert (tmp_path / "output/baseline-returned.snap").read_text() == "baseline"
    assert "data/dsl/teams/james/assembly.yaml" in result.output


def test_analyze_returned_recovers_each_baseline_and_ignores_carrier(
    tmp_path, monkeypatch
):
    baseline = json.loads(INIT_SNAP.read_text())
    returned_data = json.loads(INIT_SNAP.read_text())
    returned_data["ae_data"]["ch"]["1"]["name"] = "Vocal"
    returned_data["ae_data"]["ch"]["1"]["fdr"] = 0
    returned_data["ae_data"]["ch"]["36"]["name"] = "SW PROVENANCE"
    returned_data["ae_data"]["ch"]["36"]["tags"] = "#sw1-AIVMPKS63JMJK"
    returned = tmp_path / "returned.snap"
    returned.write_text(json.dumps(returned_data))
    match = type(
        "Match",
        (),
        {"commit": "a" * 40, "assembly_path": "data/dsl/teams/james/assembly.yaml"},
    )()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        "snapwright.cli.resolve_snapshot_provenance", lambda *_: match
    )

    def reconstruct(_match, _repo, output):
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(baseline))
        return output

    monkeypatch.setattr("snapwright.cli.reconstruct_baseline", reconstruct)
    result = CliRunner().invoke(
        main, ["analyze-returned", str(returned), "--min-occurrences", "1"]
    )

    assert result.exit_code == 0, result.output
    report = (tmp_path / "output/evolution-report.md").read_text()
    assert "Vocal" in report
    assert "SW PROVENANCE" not in report
