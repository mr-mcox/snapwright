"""Architecture contracts for canonical retained-team defaults."""

from pathlib import Path

import pytest
import yaml

from snapwright.dsl.loader import load_assembly, resolve_musician
from snapwright.dsl.renderer import render_assembly

TEAMS_ROOT = Path("data/dsl/teams")
RETAINED_TEAMS = tuple(
    path.parent.name for path in sorted(TEAMS_ROOT.glob("*/assembly.yaml"))
)
ALLOWED_BUSES = {
    "drums",
    "inst_house",
    "inst_stream",
    "vocals",
    "delay_slap",
    "reverb_medium",
    "reverb_long",
    "monitor_1",
    "monitor_2",
    "monitor_3",
    "monitor_4",
}

PHYSICAL_BUSES = {
    1: "drums",
    2: "inst_house",
    3: "inst_stream",
    4: "vocals",
    5: "monitor_1",
    6: "monitor_2",
    7: "monitor_3",
    8: "monitor_4",
    9: "delay_slap",
    10: "reverb_medium",
    11: "reverb_long",
}


def _assembly_path(team: str) -> Path:
    return TEAMS_ROOT / team / "assembly.yaml"


@pytest.mark.parametrize("team", RETAINED_TEAMS)
def test_retained_team_uses_canonical_buses_and_unity_defaults(team):
    path = _assembly_path(team)
    assembly, dsl_root = load_assembly(path)
    rendered = render_assembly(path)
    for musician, entry in assembly.musicians.items():
        resolved_sends = resolve_musician(entry, dsl_root).get("sends", {})
        assert set(resolved_sends) <= ALLOWED_BUSES, musician
        if "inst_stream" in resolved_sends:
            assert resolved_sends["inst_stream"] == 0.0, musician
    for channel in assembly.channels:
        assert rendered["ae_data"]["ch"][str(channel)]["fdr"] == 0.0


@pytest.mark.parametrize("team", RETAINED_TEAMS)
def test_retained_team_uses_canonical_physical_bus_layout(team):
    assembly, _ = load_assembly(_assembly_path(team))
    assert assembly.buses == PHYSICAL_BUSES


@pytest.mark.parametrize("team", RETAINED_TEAMS)
def test_spatial_fx_are_ready_but_silent_at_startup(team):
    assembly, dsl_root = load_assembly(_assembly_path(team))
    rendered = render_assembly(_assembly_path(team))

    for bus_num in (9, 10, 11):
        assert rendered["ae_data"]["bus"][str(bus_num)]["mute"] is False

    spatial_fx = {"delay_slap", "reverb_medium", "reverb_long"}
    for ch_num, musician in assembly.channels.items():
        declared = resolve_musician(
            assembly.musicians[musician], dsl_root
        ).get("sends", {})
        for bus_name in spatial_fx & declared.keys():
            bus_num = next(
                number for number, name in assembly.buses.items()
                if name == bus_name
            )
            send = rendered["ae_data"]["ch"][str(ch_num)]["send"][str(bus_num)]
            assert send["on"] is True
            assert send["lvl"] == -144.0, (
                f"{team} {musician} {bus_name} must start silent"
            )


@pytest.mark.parametrize("team", RETAINED_TEAMS)
def test_retained_assembly_does_not_own_gain_staging(team):
    raw = yaml.safe_load(_assembly_path(team).read_text())

    for musician, entry in raw["musicians"].items():
        assert "preamp_gain" not in entry, musician
        assert "trim" not in entry, musician


def test_canonical_instrument_routing():
    expected = {
        ("james", "piano"): (-7.8, 0.0),
        ("justin", "piano"): (-7.8, 0.0),
        ("morks", "piano"): (-7.06, 0.0),
        ("pankow", "piano"): (-7.8, 0.0),
    }
    for (team, musician), (house, stream) in expected.items():
        assembly, _ = load_assembly(_assembly_path(team))
        sends = assembly.musicians[musician].sends
        assert sends["inst_house"] == house
        assert sends["inst_stream"] == stream

    justin, _ = load_assembly(_assembly_path("justin"))
    assert justin.musicians["e-guitar"].sends["inst_house"] == -8.2
    assert justin.musicians["e-guitar"].sends["inst_stream"] == 0.0

    james, _ = load_assembly(_assembly_path("james"))
    assert james.musicians["area-mic"].sends == {"inst_stream": 0.0}


def test_morks_and_pankow_clear_ch15_for_house_piano_by_swapping_ch13():
    expected = {
        "morks": "beth-keys",
        "pankow": "todd-guitar",
    }
    for team, moved_musician in expected.items():
        assembly, _ = load_assembly(_assembly_path(team))
        rendered = render_assembly(_assembly_path(team))

        assert assembly.channels[13] == moved_musician
        assert 15 not in assembly.channels
        assert rendered["ae_data"]["ch"]["15"]["in"]["conn"]["in"] == 1
        moved_input = assembly.inputs[moved_musician].input
        assert rendered["ae_data"]["ch"]["13"]["in"]["conn"]["in"] == moved_input


def test_gain_staging_resolves_from_sources():
    expected = {
        ("james", "guitar"): {"preamp_gain": 38},
        ("levin", "keys"): {"preamp_gain": 38},
        ("jonas", "jonas-keys"): {"preamp_gain": 33},
        ("james", "flute"): {"preamp_gain": 33, "trim": 3.2},
        ("james", "area-mic"): {"preamp_gain": 43, "trim": 9},
    }
    for (team, musician), fields in expected.items():
        assembly, dsl_root = load_assembly(_assembly_path(team))
        resolved = resolve_musician(assembly.musicians[musician], dsl_root)
        for field, value in fields.items():
            assert resolved[field] == value


def test_youth_is_not_a_render_target():
    assert not (TEAMS_ROOT / "youth").exists()
    assert Path("data/dsl/musicians/youth-vox.yaml").exists()


@pytest.mark.parametrize("team", RETAINED_TEAMS)
def test_always_wired_sources_are_team_deltas_over_infrastructure(team):
    path = _assembly_path(team)
    raw = yaml.safe_load(path.read_text())
    fixed = {"kick", "snare", "tom", "overhead", "bass", "piano"}
    fixed_channels = {1, 2, 3, 4, 5, 15}

    assert fixed_channels.isdisjoint(raw["channels"])
    assert fixed.isdisjoint(raw["inputs"])
    for source in fixed & raw["musicians"].keys():
        assert "inherits" not in raw["musicians"][source]
    rendered = render_assembly(path)
    assert rendered["ae_data"]["ch"]["1"]["name"] == "Kick"
    expected_bass_name = "Ava" if team == "morks" else "Bass"
    assert rendered["ae_data"]["ch"]["5"]["name"] == expected_bass_name
    assert rendered["ae_data"]["ch"]["15"]["name"] == "Piano"
    expected_kit_mute = team in {"levin", "morks"}
    assert rendered["ae_data"]["ch"]["1"]["mute"] is expected_kit_mute
