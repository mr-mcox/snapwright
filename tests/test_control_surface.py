"""Control-surface contracts that depend on a rendered team assembly."""

from pathlib import Path

import pytest

from snapwright.dsl.infrastructure import get_infra_channel_names
from snapwright.dsl.loader import load_assembly, resolve_musician
from snapwright.dsl.renderer import render_assembly

TEAMS_ROOT = Path("data/dsl/teams")
RETAINED_TEAMS = tuple(
    path.parent.name for path in sorted(TEAMS_ROOT.glob("*/assembly.yaml"))
)
SPATIAL_FX = ("delay_slap", "reverb_medium", "reverb_long")
OFF_STRIP = {"type": "OFF", "i": 0, "dst": 1}


def _assembly_path(team: str) -> Path:
    return TEAMS_ROOT / team / "assembly.yaml"


def _expected_group(assembly, dsl_root, *, vocals: bool) -> list[dict]:
    strips = []
    channels = dict(assembly.channels)
    explicitly_placed = set(channels.values())
    for musician, ch_num in get_infra_channel_names().items():
        if musician in assembly.musicians and musician not in explicitly_placed:
            channels[ch_num] = musician
    for ch_num, musician in channels.items():
        if (ch_num >= 25) != vocals:
            continue
        resolved = resolve_musician(assembly.musicians[musician], dsl_root)
        if resolved.get("mute", False):
            continue
        sends = resolved.get("sends", {})
        for bus_name in SPATIAL_FX:
            if bus_name not in sends:
                continue
            bus_num = next(
                number for number, name in assembly.buses.items()
                if name == bus_name
            )
            strips.append({"type": "SENDS", "i": ch_num, "dst": bus_num})
    return strips


@pytest.mark.parametrize("team", RETAINED_TEAMS)
def test_left_user1_is_complete_team_spatial_fx_layout(team):
    assembly, dsl_root = load_assembly(_assembly_path(team))
    bank = render_assembly(_assembly_path(team))["ce_data"]["layer"]["L"]["6"]

    vocal_strips = _expected_group(assembly, dsl_root, vocals=True)
    instrument_strips = _expected_group(assembly, dsl_root, vocals=False)
    assert len(vocal_strips) <= 8
    assert len(instrument_strips) <= 16

    expected = {
        str(position): OFF_STRIP.copy() for position in range(1, 25)
    }
    for position, strip in enumerate(vocal_strips, start=1):
        expected[str(position)] = strip
    for position, strip in enumerate(instrument_strips, start=9):
        expected[str(position)] = strip

    assert {key: bank[key] for key in expected} == expected


def test_james_user1_excludes_muted_channels_and_separates_instruments():
    bank = render_assembly(_assembly_path("james"))["ce_data"]["layer"]["L"]["6"]

    assert bank["1"] == {"type": "SENDS", "i": 25, "dst": 9}
    assert bank["2"] == {"type": "SENDS", "i": 27, "dst": 10}
    assert bank["3"] == {"type": "SENDS", "i": 28, "dst": 10}
    assert bank["8"] == OFF_STRIP
    assert bank["9"] == {"type": "SENDS", "i": 14, "dst": 10}
    assert all(bank[str(position)] == OFF_STRIP for position in range(10, 25))
