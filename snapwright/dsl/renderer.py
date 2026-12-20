"""Render a DSL assembly to a Wing .snap dict.

Architecture ids cited below refer to docs/architecture/README.md.

Layers, in order (G1 · Init.snap is the only foundation;
G2 · infrastructure before team):
  1. snap_template(): Init.snap + firmware patches + infrastructure.yaml
  2. Infrastructure-owned channels (handheld, headset) from their musician files
  3. Each assembly channel, starting from the post-infrastructure channel state:
     identity, input routing, processing, sends (submix/FX POST, monitor PRE)
  4. Assembly monitors as offsets, then stage box labels and channel tags

When the DSL names a processing model other than Wing's default (STD / COMP / GATE),
that block is rebuilt from scratch so old-model params aren't left behind (G10).

Channels not listed in the assembly keep their post-infrastructure state.
"""

from __future__ import annotations

import copy
from pathlib import Path

import yaml as _yaml

from snapwright.dsl.constants import MONITOR_BUS_NUMBERS
from snapwright.dsl.infrastructure import (
    build_mgrp_slug_map,
    get_infra_channel_names,
    get_p16_slots,
    patch_channel_firmware,
)
from snapwright.dsl.loader import _deep_merge, load_assembly, resolve_musician
from snapwright.dsl.schema import AssemblyDef, MusicianEntry
from snapwright.wing.defaults import snap_template
from snapwright.wing.writer import save_snap

# ---------------------------------------------------------------------------
# Send key constants
# ---------------------------------------------------------------------------

_MIX_SEND_KEYS = [
    str(i) for i in range(1, 17) if i not in MONITOR_BUS_NUMBERS
]
_MON_SEND_KEYS = [str(i) for i in sorted(MONITOR_BUS_NUMBERS)]
_MX_SEND_KEYS = [f"MX{i}" for i in range(1, 9)]  # personal monitors (PRE + plink)
_ALL_SEND_KEYS = _MIX_SEND_KEYS + _MON_SEND_KEYS + _MX_SEND_KEYS
_SPATIAL_FX_SENDS = {"delay_slap", "reverb_medium", "reverb_long"}

_SEND_OFF_POST = {
    "on": False,
    "lvl": -144.0,
    "pon": False,
    "mode": "POST",
    "plink": False,
    "pan": 0,
}
_SEND_OFF_PRE = {
    "on": False,
    "lvl": -144.0,
    "pon": False,
    "mode": "PRE",
    "plink": False,
    "pan": 0,
}
_SEND_OFF_MX = {
    "on": False,
    "lvl": -144.0,
    "pon": False,
    "mode": "PRE",
    "plink": True,
    "pan": 0,
}

_FLT_SLOPE_DEFAULTS = {"lcs": "24", "hcs": "12"}
_IN_SET_DELAY_DEFAULT = 0.100000001

_SOURCE_GROUP_MAP = {
    "stage-box": "A",
    "local": "B",
    "usb": "C",
    "off": "OFF",
}

_INFRA_YAML_PATH = (
    Path(__file__).parent.parent.parent / "data" / "dsl" / "infrastructure.yaml"
)
_TAPWID_DEFAULT = 100

# Wing factory default models — switching away from these rebuilds the dict (G10)
_DEFAULT_EQ_MODEL = "STD"
_DEFAULT_DYN_MODEL = "COMP"
_DEFAULT_GATE_MODEL = "GATE"


# ---------------------------------------------------------------------------
# Tag building
# ---------------------------------------------------------------------------


def build_tags(dcas: list[int], mute_groups: list[int]) -> str:
    """Build a Wing tag string from DCA and mute-group membership lists.

    Tag format: comma-separated #D<n> tokens (DCAs) then #M<n> tokens (mgrps).
    Order within each group preserves input list order.
    Empty lists produce an empty string.
    """
    parts = [f"#D{n}" for n in dcas] + [f"#M{n}" for n in mute_groups]
    return ",".join(parts)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def render_assembly(
    assembly_path: str | Path,
    output_path: str | Path | None = None,
    *,
    provenance: str | None = None,
) -> dict:
    """Render a team assembly to a Wing snap dict.

    If output_path is given, also writes the .snap file.
    Returns the full snap dict.
    """
    assembly, dsl_root = load_assembly(assembly_path)
    if 36 in assembly.channels:
        raise ValueError("channel 36 is reserved for snapshot provenance")
    snap = _render(assembly, dsl_root)
    if provenance is not None:
        _stamp_provenance(snap, provenance)

    if output_path is not None:
        save_snap(snap, output_path)


    return snap


def _stamp_provenance(snap: dict, provenance: str) -> None:
    """Reserve ch36 as the muted, unrouted provenance carrier."""
    carrier = snap["ae_data"]["ch"]["36"]
    carrier["name"] = "SW PROVENANCE"
    carrier["mute"] = True
    carrier["fdr"] = -144
    carrier["tags"] = provenance
    for route in carrier["main"].values():
        route["on"] = False
    for send in carrier["send"].values():
        send["on"] = False


# ---------------------------------------------------------------------------
# Internal rendering
# ---------------------------------------------------------------------------


def _render(assembly: AssemblyDef, dsl_root: Path) -> dict:
    snap = snap_template()
    mgrp_slug_map = build_mgrp_slug_map()
    # Build reverse map: logical bus name -> physical bus number (as string)
    bus_by_name: dict[str, str] = {
        name: str(num) for num, name in assembly.buses.items()
    }
    # Build musician-to-channel reverse map for the monitors offset pass.
    # Seed with infrastructure channel names so monitor sends work for
    # channels like handheld/headset even if not listed in assembly.channels.
    infra_channel_names = get_infra_channel_names()
    infra_channel_numbers = set(infra_channel_names.values())
    musician_to_ch: dict[str, int] = dict(infra_channel_names)
    musician_to_ch.update(
        {name: num for num, name in assembly.channels.items()}
    )
    # A team may specialize a fixed infrastructure source without owning its
    # channel placement. Existing explicit placements remain valid during migration.
    explicitly_placed = set(assembly.channels.values())
    implicit_names = (
        infra_channel_names.keys()
        & assembly.musicians.keys()
        - explicitly_placed
    )
    implicit_channels = {
        infra_channel_names[name]: name for name in implicit_names
    }
    team_channels = implicit_channels | assembly.channels
    # Apply firmware patch to ALL channels (Init.snap predates these fields)
    _patch_all_channels(snap)
    # Apply infrastructure channels from musician files. Must happen after
    # _patch_all_channels so slope/delay defaults are in place. Keep their
    # resolutions in the same map as team channels for downstream consumers.
    resolved_by_ch = _render_infra_channels(snap, dsl_root, bus_by_name)
    # Resolve and render each team channel over its infrastructure base.
    for ch_num, musician_name in team_channels.items():
        entry = assembly.musicians[musician_name]
        team_resolved = resolve_musician(entry, dsl_root)
        resolved = _deep_merge(resolved_by_ch.get(ch_num, {}), team_resolved)
        resolved_by_ch[ch_num] = resolved
        ch = copy.deepcopy(snap["ae_data"]["ch"][str(ch_num)])
        # Init keeps unused channels down; placement makes a channel active at unity.
        ch["fdr"] = 0.0
        # Ordinary channels are off to house unless their DSL explicitly opts in.
        # Infrastructure-owned channels preserve their rendered base so a thin
        # team override cannot erase a canonical direct-main route.
        if ch_num not in infra_channel_numbers:
            ch["main"]["1"]["on"] = False
        _patch_firmware(ch)
        _apply_identity(ch, resolved)
        # Mentioning an infrastructure channel in the assembly activates it;
        # an explicit team mute still wins.
        if ch_num in infra_channel_numbers and "mute" not in team_resolved:
            ch["mute"] = False
        _apply_input(ch, assembly, musician_name)
        _apply_processing(ch, resolved.get("processing", {}))
        _apply_sends(ch, bus_by_name, resolved.get("sends", {}))
        snap["ae_data"]["ch"][str(ch_num)] = ch

    _apply_team_user1(snap, resolved_by_ch, bus_by_name)

    # Apply assembly monitors as additive offsets on top of musician-file defaults.
    # If the musician has no default for a monitor (send is off), treat as absolute.
    for monitor_name, musician_offsets in assembly.monitors.items():
        bus_key = bus_by_name.get(monitor_name)
        if bus_key is None:
            known = list(assembly.buses.values())
            raise ValueError(
                f"Monitor {monitor_name!r} not found in buses: {known}"
            )
        for musician_name, offset in musician_offsets.items():
            ch_num = musician_to_ch.get(musician_name)
            if ch_num is None:
                continue
            send = snap["ae_data"]["ch"][str(ch_num)]["send"][bus_key]
            if send.get("on"):
                send["lvl"] = (
                    send["lvl"] + offset
                )  # additive: shift from musician default
            else:
                send["lvl"] = offset  # no default: treat as absolute
                send["on"] = True
                send["mode"] = "PRE"

    # Apply personal mixer assembly (MX sends + USR channel assignments)
    if assembly.personal_mixer is not None:
        _apply_personal_mixer_assembly(
            snap, assembly, musician_to_ch, _load_p16_slots()
        )

    # Write stage box labels (name, icon, preamp gain) for all assembly inputs
    _apply_stage_box_labels(snap, assembly, dsl_root)
    # Write channel tags — renderer owns ch.tags completely
    _apply_channel_tags(snap, resolved_by_ch, resolved_by_ch, mgrp_slug_map)

    return snap


def _apply_team_user1(
    snap: dict,
    resolved_by_ch: dict[int, dict],
    bus_by_name: dict[str, str],
) -> None:
    """Write the complete left USER1 bank from active assembly FX sends."""
    bank = snap["ce_data"]["layer"]["L"]["6"]
    for position in range(1, 25):
        bank[str(position)] = {"type": "OFF", "i": 0, "dst": 1}

    for channel_range, first_position, capacity in (
        (range(25, 37), 1, 8),
        (range(1, 25), 9, 16),
    ):
        strips = []
        for ch_num in channel_range:
            resolved = resolved_by_ch.get(ch_num)
            channel = snap["ae_data"]["ch"][str(ch_num)]
            if resolved is None or channel.get("mute", False):
                continue
            sends = resolved.get("sends", {})
            for bus_name in ("delay_slap", "reverb_medium", "reverb_long"):
                bus_num = bus_by_name.get(bus_name)
                if bus_name in sends and bus_num is not None:
                    strips.append(
                        {"type": "SENDS", "i": ch_num, "dst": int(bus_num)}
                    )
        if len(strips) > capacity:
            raise ValueError(
                f"USER1 layout has {len(strips)} sends for {capacity} strips"
            )
        for offset, strip in enumerate(strips):
            bank[str(first_position + offset)] = strip


def _patch_all_channels(snap: dict) -> None:
    """Apply firmware-level defaults to every channel (Init.snap predates them)."""
    for ch_dict in snap["ae_data"]["ch"].values():
        ch_dict["in"]["set"]["dly"] = _IN_SET_DELAY_DEFAULT
        for field, value in _FLT_SLOPE_DEFAULTS.items():
            if field not in ch_dict["flt"]:
                ch_dict["flt"][field] = value


def _load_p16_slots() -> list[dict]:
    """Load and parse P16 slot topology from infrastructure.yaml."""
    import yaml as _yaml  # noqa: PLC0415

    _infra_path = (
        Path(__file__).parent.parent.parent / "data" / "dsl" / "infrastructure.yaml"
    )
    return get_p16_slots(_yaml.safe_load(_infra_path.read_text()))


def _render_infra_channels(
    snap: dict, dsl_root: Path, bus_by_name: dict[str, str]
) -> dict[int, dict]:
    """Render fixed infrastructure channels and return their resolved configs.
    Reads infra_channels: from infrastructure.yaml, resolves each musician file,
    and applies the full channel pipeline. Teams may override these bases, while
    downstream layout and routing consume one combined resolved-channel map.
    """
    raw = _yaml.safe_load(_INFRA_YAML_PATH.read_text()) or {}
    infra_channels = raw.get("infra_channels") or {}
    resolved_by_ch: dict[int, dict] = {}
    if not infra_channels:
        return resolved_by_ch

    io_a = snap["ae_data"]["io"]["in"]["A"]

    for ch_num_raw, ch_cfg in infra_channels.items():
        ch_num = int(ch_num_raw)
        if not isinstance(ch_cfg, dict):
            continue

        input_slot = ch_cfg.get("input")  # stage-box slot number

        # Build a MusicianEntry from the infra_channels config (inherits + overrides)
        entry_data = {k: v for k, v in ch_cfg.items() if k != "input"}
        entry = MusicianEntry.model_validate(entry_data)
        resolved = resolve_musician(entry, dsl_root)
        resolved_by_ch[ch_num] = resolved

        ch = snap["ae_data"]["ch"][str(ch_num)]
        _patch_firmware(ch)
        # Infrastructure sources are off the direct house path unless their
        # canonical config explicitly opts in (for example handheld/headset).
        ch["main"]["1"]["on"] = False
        _apply_identity(ch, resolved)
        _apply_processing(ch, resolved.get("processing", {}))
        _apply_sends(ch, bus_by_name, resolved.get("sends", {}))

        # Input routing
        if input_slot is not None:
            ch["in"]["conn"]["grp"] = "A"
            ch["in"]["conn"]["in"] = int(input_slot)
            ch["in"]["conn"]["altgrp"] = "OFF"
            ch["in"]["conn"]["altin"] = 1

        # Stage box label (name, icon, preamp gain)
        if input_slot is not None:
            slot_key = str(input_slot)
            if slot_key in io_a:
                slot_dict = io_a[slot_key]
                if resolved.get("name") is not None:
                    slot_dict["name"] = resolved["name"]
                if resolved.get("icon") is not None:
                    slot_dict["icon"] = resolved["icon"]
                if resolved.get("preamp_gain") is not None:
                    slot_dict["g"] = resolved["preamp_gain"]

    return resolved_by_ch


def _patch_firmware(ch: dict) -> None:

    if "tapwid" not in ch:
        ch["tapwid"] = _TAPWID_DEFAULT
    ch["in"]["set"]["dly"] = _IN_SET_DELAY_DEFAULT
    for field, value in _FLT_SLOPE_DEFAULTS.items():
        if field not in ch["flt"]:
            ch["flt"][field] = value
    # Firmware Q correction: Init.snap uses ~1.0, current firmware uses √2
    patch_channel_firmware(ch)


def _apply_identity_main(ch: dict, resolved: dict) -> None:
    if "main_on" in resolved:
        ch["main"]["1"]["on"] = resolved["main_on"]
    if "main_2_on" in resolved:
        ch["main"]["2"]["on"] = resolved["main_2_on"]
    if "main_2_lvl" in resolved:
        ch["main"]["2"]["lvl"] = resolved["main_2_lvl"]


def _apply_identity(ch: dict, resolved: dict) -> None:
    if "name" in resolved:
        ch["name"] = resolved["name"]
    if "color" in resolved:
        ch["col"] = resolved["color"]
    if "icon" in resolved:
        ch["icon"] = resolved["icon"]
    if "mute" in resolved:
        ch["mute"] = resolved["mute"]
    if "fader" in resolved:
        ch["fdr"] = resolved["fader"]
    if "trim" in resolved:
        ch["in"]["set"]["trim"] = resolved["trim"]
    _apply_identity_main(ch, resolved)
    if "preins" in resolved:
        ch["preins"]["ins"] = resolved["preins"]
        ch["preins"]["on"] = True
    if "ptap" in resolved:
        ch["ptap"] = str(resolved["ptap"])

def _apply_input(ch: dict, assembly: AssemblyDef, musician_name: str) -> None:
    assignment = assembly.inputs.get(musician_name)
    if assignment is None:
        return
    grp = _SOURCE_GROUP_MAP.get(assignment.source)
    if grp is None:
        raise ValueError(f"Unknown input source: {assignment.source!r}")
    ch["in"]["conn"]["grp"] = grp
    ch["in"]["conn"]["in"] = assignment.input
    ch["in"]["conn"]["altgrp"] = "OFF"
    ch["in"]["conn"]["altin"] = 1


def _apply_stage_box_labels(
    snap: dict,
    assembly: AssemblyDef,
    dsl_root: Path,
) -> None:
    """Write name, icon, and preamp gain to io.in.A[slot] for each assembly input.

    Only stage-box inputs are written. Other sources (local, usb) are skipped.
    Slots not in the assembly keep Init.snap defaults (blank name, 0 gain).
    """
    io_a = snap["ae_data"]["io"]["in"]["A"]
    for musician_name, assignment in assembly.inputs.items():
        if assignment.source != "stage-box":
            continue
        slot = str(assignment.input)
        if slot not in io_a:
            continue
        entry = assembly.musicians.get(musician_name)
        if entry is None:
            continue
        resolved = resolve_musician(entry, dsl_root)
        slot_dict = io_a[slot]
        if resolved.get("name") is not None:
            slot_dict["name"] = resolved["name"]
        if resolved.get("icon") is not None:
            slot_dict["icon"] = resolved["icon"]
        if resolved.get("preamp_gain") is not None:
            slot_dict["g"] = resolved["preamp_gain"]

def _apply_channel_tags(
    snap: dict,
    channels: dict[int, str],
    resolved_by_ch: dict[int, dict],
    mgrp_slug_map: dict[str, int],
) -> None:
    """Write ch.tags for all channels — renderer owns this field completely.
    Assembly channels: mute_groups / dcas are resolved from the musician file
    inheritance stack, then translated from names to numbers via the
    infrastructure slug map.
    Non-assembly channels: tags = "" — explicit, no merge with base template.
    """
    all_ch = snap["ae_data"]["ch"]
    # Clear all first — renderer owns tags; no merge with base template
    for ch_dict in all_ch.values():
        ch_dict["tags"] = ""
    for ch_num in channels:
        ch_key = str(ch_num)
        if ch_key not in all_ch:
            continue
        resolved = resolved_by_ch.get(ch_num, {})
        mgrp_names = resolved.get("mute_groups") or []
        dca_names = resolved.get("dcas") or []
        mgrps = _resolve_group_nums(mgrp_names, mgrp_slug_map)
        dcas = _resolve_group_nums(dca_names, mgrp_slug_map)
        all_ch[ch_key]["tags"] = build_tags(dcas, mgrps)


def _resolve_group_nums(names: list[str], slug_map: dict[str, int]) -> list[int]:
    """Translate a list of group name strings to Wing group numbers.

    Names are matched case-insensitively against the slug map.
    Unknown names are silently skipped (safe during incremental rollout).
    """
    return [slug_map[n.lower()] for n in names if n.lower() in slug_map]


def _apply_processing(ch: dict, processing: dict) -> None:
    if not processing:
        return
    if "filters" in processing:
        _apply_filters(ch, processing["filters"])
    if "eq" in processing:
        _apply_eq(ch, processing["eq"])
    if "dynamics" in processing:
        _apply_dynamics(ch, processing["dynamics"])
    if "gate" in processing:
        _apply_gate(ch, processing["gate"])


# ---------------------------------------------------------------------------
# Filters
# ---------------------------------------------------------------------------

_FILTER_MAP = {
    "hpf_on": "lc",
    "hpf_freq": "lcf",
    "hpf_slope": "lcs",
    "lpf_on": "hc",
    "lpf_freq": "hcf",
    "tilt_on": "tf",
    "tilt": "tilt",
}


def _apply_filters(ch: dict, flt: dict) -> None:
    for dsl_key, wing_key in _FILTER_MAP.items():
        if flt.get(dsl_key) is not None:
            ch["flt"][wing_key] = flt[dsl_key]


# ---------------------------------------------------------------------------
# EQ
# ---------------------------------------------------------------------------

_DECLARED_EQ_KEYS = {"on", "model", "low_shelf", "bands", "high_shelf"}


def _apply_eq(ch: dict, eq: dict) -> None:
    model = eq.get("model")
    on = eq.get("on")

    if model is None or model == _DEFAULT_EQ_MODEL:
        # Same model as the factory default — patch individual fields, keep defaults
        if on is not None:
            ch["eq"]["on"] = on
        if model is not None:
            ch["eq"]["mdl"] = model
        _apply_std_eq_fields(ch["eq"], eq)
        _apply_eq_extras(ch["eq"], eq)
    else:
        # Different model — rebuild from scratch (Wing drops old-model params)
        new_eq: dict = {"on": on if on is not None else False, "mdl": model, "mix": 100}
        _apply_std_eq_fields(new_eq, eq)
        _apply_eq_extras(new_eq, eq)
        ch["eq"] = new_eq


def _apply_eq_shelf(target: dict, shelf: dict, prefix: str) -> None:
    if shelf.get("gain") is not None:
        target[f"{prefix}g"] = shelf["gain"]
    if shelf.get("freq") is not None:
        target[f"{prefix}f"] = shelf["freq"]


def _apply_std_eq_fields(target: dict, eq: dict) -> None:
    """Write typed STD-model fields (low_shelf, bands, high_shelf)."""
    if eq.get("low_shelf"):
        _apply_eq_shelf(target, eq["low_shelf"], "l")
    if eq.get("bands"):
        for i, band in enumerate(eq["bands"][:4]):
            k = str(i + 1)
            if band.get("gain") is not None:
                target[f"{k}g"] = band["gain"]
            if band.get("freq") is not None:
                target[f"{k}f"] = band["freq"]
            if band.get("q") is not None:
                target[f"{k}q"] = band["q"]
    if eq.get("high_shelf"):
        _apply_eq_shelf(target, eq["high_shelf"], "h")

def _apply_eq_extras(target: dict, eq: dict) -> None:
    """Pass through any non-declared EQ keys (SOUL, PULSAR, E88 params)."""
    for k, v in eq.items():
        if k not in _DECLARED_EQ_KEYS and v is not None:
            target[k] = v


# ---------------------------------------------------------------------------
# Dynamics
# ---------------------------------------------------------------------------

_DECLARED_DYN_KEYS = {"on", "model", "leveler", "compressor"}


def _apply_ecl33_leveler(new_dyn: dict, lv: dict) -> None:
    new_dyn["lon"] = lv.get("on", False)
    new_dyn["lthr"] = lv.get("threshold", -10.0)
    new_dyn["lrec"] = str(int(lv.get("recovery", 50)))
    new_dyn["lfast"] = lv.get("fast", False)


def _apply_ecl33_compressor(new_dyn: dict, co: dict) -> None:
    new_dyn["con"] = co.get("on", False)
    new_dyn["cthr"] = co.get("threshold", -10.0)
    new_dyn["ratio"] = co.get("ratio", 3.0)
    new_dyn["crec"] = str(int(co.get("recovery", 100)))
    new_dyn["cfast"] = co.get("fast", False)


def _apply_dyn_extras(target: dict, dyn: dict) -> None:
    """Copy undeclared dynamics keys straight through."""
    for k, v in dyn.items():
        if k not in _DECLARED_DYN_KEYS and v is not None:
            target[k] = v


def _apply_dynamics(ch: dict, dyn: dict) -> None:
    model = dyn.get("model")
    on = dyn.get("on")

    if model == "ECL33":
        # Rebuild from scratch — ECL33 has a completely different shape
        new_dyn: dict = {
            "on": on if on is not None else False,
            "mdl": "ECL33",
            "mix": 100,
            "gain": 0,
            "cgain": 0,
        }
        if dyn.get("leveler"):
            _apply_ecl33_leveler(new_dyn, dyn["leveler"])
        if dyn.get("compressor"):
            _apply_ecl33_compressor(new_dyn, dyn["compressor"])
        ch["dyn"] = new_dyn
    elif model is None or model == _DEFAULT_DYN_MODEL:
        # Same model as the factory default — patch individual fields
        if on is not None:
            ch["dyn"]["on"] = on
        if model is not None:
            ch["dyn"]["mdl"] = model
        _apply_dyn_extras(ch["dyn"], dyn)

    else:
        # Different model (LA, NSTR, 9000C, …) — rebuild from scratch
        new_dyn = {
            "on": on if on is not None else False,
            "mdl": model,
            "mix": 100,
            "gain": 0,
        }
        _apply_dyn_extras(new_dyn, dyn)
        ch["dyn"] = new_dyn

# ---------------------------------------------------------------------------
# Gate
# ---------------------------------------------------------------------------

_TYPED_GATE_MAP = {
    "threshold": "thr",
    "range": "range",
    "attack": "att",
    "hold": "hld",
    "release": "rel",
    "ratio": "ratio",
}
_DECLARED_GATE_KEYS = {"on", "model"} | set(_TYPED_GATE_MAP.keys())


def _apply_typed_gate_params(target: dict, gate: dict) -> None:
    for dsl_key, wing_key in _TYPED_GATE_MAP.items():
        if gate.get(dsl_key) is not None:
            target[wing_key] = gate[dsl_key]


def _apply_gate_extras(target: dict, gate: dict) -> None:
    for k, v in gate.items():
        if k not in _DECLARED_GATE_KEYS and v is not None:
            target[k] = v


def _apply_gate(ch: dict, gate: dict) -> None:
    model = gate.get("model")
    on = gate.get("on")
    if model is None or model == _DEFAULT_GATE_MODEL:
        # Same model as the factory default — patch individual fields
        if on is not None:
            ch["gate"]["on"] = on
        if model is not None:
            ch["gate"]["mdl"] = model
        _apply_typed_gate_params(ch["gate"], gate)
        _apply_gate_extras(ch["gate"], gate)
    else:
        # Different model (PSE, RIDE, 9000G, …) — rebuild from scratch
        new_gate: dict = {
            "on": on if on is not None else False,
            "mdl": model, "mix": 100, "gain": 0,
        }
        _apply_typed_gate_params(new_gate, gate)
        _apply_gate_extras(new_gate, gate)
        ch["gate"] = new_gate

# ---------------------------------------------------------------------------
# Sends
# ---------------------------------------------------------------------------


def _apply_sends(
    ch: dict,
    bus_by_name: dict[str, str],
    all_sends: dict[str, float],
) -> None:
    """Build the complete send dict for this channel from resolved sends.

    PRE mode is used for monitor buses (physical bus number in MONITOR_BUS_NUMBERS).
    POST mode is used for every non-monitor bus.
    Logical names not found in bus_by_name are silently ignored (allows
    musician files to reference buses that only exist on some teams).
    """
    sends: dict[str, dict] = {}

    for key in _ALL_SEND_KEYS:
        if key.startswith("MX"):
            sends[key] = copy.deepcopy(_SEND_OFF_MX)
        elif key in _MON_SEND_KEYS:
            sends[key] = copy.deepcopy(_SEND_OFF_PRE)
        else:
            sends[key] = copy.deepcopy(_SEND_OFF_POST)
    for logical_name, level in all_sends.items():
        bus_key = bus_by_name.get(logical_name)
        if bus_key is None:
            continue  # silently skip — this bus isn't in this team's assembly
        is_monitor = int(bus_key) in MONITOR_BUS_NUMBERS
        sends[bus_key]["on"] = True
        sends[bus_key]["lvl"] = (
            -144.0 if logical_name in _SPATIAL_FX_SENDS else level
        )
        sends[bus_key]["mode"] = "PRE" if is_monitor else "POST"
    ch["send"] = sends


# ---------------------------------------------------------------------------
# Personal mixer assembly rendering
# ---------------------------------------------------------------------------


def _apply_personal_mixer_assembly(
    snap: dict,
    assembly: AssemblyDef,
    musician_to_ch: dict[str, int],
    slots: list[dict],
) -> None:
    """Write MX channel sends (groups) and USR source assignments (individuals).
    assembly.personal_mixer is a flat dict: slot-label → [musician, ...].
    Tap points come from the slot definition in infrastructure (already parsed
    into `slots`). Infrastructure has already written matrix names and io.out.
    """
    ae = snap["ae_data"]
    pm = assembly.personal_mixer or {}
    for s in slots:
        if s["type"] == "group":
            _apply_group_slot(ae, pm, musician_to_ch, s)
        elif s["type"] == "individual":
            _apply_individual_slot(ae, pm, musician_to_ch, s)
        # monitor and off slots: fully handled by infrastructure


def _apply_group_slot(
    ae: dict,
    pm: dict[str, list[str]],
    musician_to_ch: dict[str, int],
    slot: dict,
) -> None:
    """Write send.MX{n} on each musician channel assigned to this group slot."""
    label = slot["label"]
    mx_key = f"MX{slot['mx_num']}"
    musicians = pm.get(label) or []
    for musician_name in musicians:
        ch_num = musician_to_ch.get(musician_name)
        if ch_num is None:
            continue  # musician not on this team
        send = ae["ch"][str(ch_num)]["send"][mx_key]
        send["on"] = True
        send["lvl"] = 0.0
        # mode=PRE, plink=True already set by _apply_sends default


def _apply_individual_slot(
    ae: dict,
    pm: dict[str, list[str]],
    musician_to_ch: dict[str, int],
    slot: dict,
) -> None:
    """Write USR source channel assignment for this individual slot.

    Raises ValueError if the musician list has more than one entry.
    """
    label = slot["label"]
    usr_key = str(slot["usr_num"])
    musicians = pm.get(label) or []

    if len(musicians) > 1:
        raise ValueError(
            f"P16 individual slot {label!r} has {len(musicians)} musicians "
            f"{musicians!r}; individual slots take exactly 0 or 1."
        )
    usr = ae["io"]["in"]["USR"][usr_key]
    if not musicians:
        return  # stays OFF — label already written by infrastructure

    ch_num = musician_to_ch.get(musicians[0])
    if ch_num is None:
        return  # musician not on this team
    usr["user"] = {
        "grp": "CH",
        "in": ch_num,
        "tap": slot["tap"],
        "lr": "L+R",
    }
