"""DSL value normalizer — quantizes floating-point noise from Wing snapshot capture.

Rules (named constants, not configurable):
  - Faders and send levels  → nearest 1.0 dB
  - EQ gain (parametric and GEQ)  → nearest 0.5 dB
  - EQ / HPF / LPF frequencies    → nearest 5 Hz
  - Preamp gain                   → nearest 0.5 dB

-144.0 is a sentinel ("fully off") and is never quantized.

The normalizer operates on the raw YAML structure — it does not parse through
the DSL schema. This keeps it schema-agnostic: the same logic handles musician
files, assembly files, and infrastructure.yaml.  Fields that don't match any
rule (FX algorithm params, dynamics timing, thresholds, etc.) pass through
unchanged.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

# ---------------------------------------------------------------------------
# Quantization steps
# ---------------------------------------------------------------------------

_FADER_STEP = 1.0  # dB — faders and send/routing levels
_EQ_GAIN_STEP = 0.5  # dB — parametric EQ gain, shelf gain, GEQ bands
_EQ_FREQ_STEP = 5.0  # Hz — EQ band freq, shelf freq, HPF/LPF freq
_PREAMP_STEP = 0.5  # dB — preamp / input gain

_SENTINEL = -144.0  # "fully off" — never quantized


def _snap(value: float, step: float) -> float:
    """Round value to the nearest multiple of step."""
    if value == _SENTINEL:
        return value
    snapped = round(value / step) * step
    # Avoid -0.0
    return snapped if snapped != 0.0 else 0.0


# ---------------------------------------------------------------------------
# Field classification
# ---------------------------------------------------------------------------
# These sets drive which dict keys get which quantization step. The normalizer
# walks the YAML tree and checks the *key name* at each level.

# Keys whose float value is a fader or routing level → 1.0 dB step
_FADER_KEYS = frozenset(
    {
        "fader",  # musician / assembly channel faders
        "fdr",  # infrastructure bus / main / DCA faders
        "lvl",  # routing send levels (bus→main, ch→bus)
    }
)

# Keys whose float value is an EQ gain → 0.5 dB step
_EQ_GAIN_KEYS = frozenset(
    {
        "gain",  # parametric band gain, shelf gain
        # GEQ band keys: bare integer strings ("20", "25", "31", ..., "20k")
        # handled separately in _is_geq_band_key()
    }
)

# Keys whose float value is a frequency → 5 Hz step
_FREQ_KEYS = frozenset(
    {
        "freq",  # parametric EQ band / shelf frequency
        "hpf_freq",  # high-pass filter cutoff
        "lpf_freq",  # low-pass filter cutoff
        # SOUL / PULSAR params (lf, hf, lmf, hmf) are unitless band-position indices
        # (1–8 scale), not Hz values — excluded intentionally.
    }
)

# Keys whose float value is a preamp gain → 0.5 dB step
_PREAMP_KEYS = frozenset(
    {
        "preamp_gain",
    }
)


def _is_geq_band_key(key: str) -> bool:
    """Return True if key looks like a GEQ band frequency label.

    GEQ keys in infrastructure.yaml are strings like "20", "25", "31", "40",
    "50", "63", "80", "100", "125", "160", "200", "250", "315", "400", "500",
    "630", "800", "1k", "1k25", "1k6", "2k", "2k5", "3k15", "4k", "5k",
    "6k3", "8k", "10k", "12k5", "16k", "20k", "TRIM".
    We match bare numeric strings and the "Nk[N]" pattern; "TRIM" is excluded
    (it's a gain trim but we treat it as EQ gain too for safety).
    """
    if key == "TRIM":
        return True
    if key.isdigit():
        return True
    # Nk / Nk25 / Nk5 / NkN style
    if "k" in key:
        parts = key.split("k")
        return (
            len(parts) == 2
            and (parts[0].isdigit() or parts[0] == "")
            and (parts[1] == "" or parts[1].isdigit())
        )
    return False


# ---------------------------------------------------------------------------
# Tree walker
# ---------------------------------------------------------------------------


def _normalize_value(key: str, value: Any) -> Any:
    """Return the normalized value for a leaf node, or the original if no
    rule applies."""
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return value
    fvalue = float(value)

    if key in _FADER_KEYS:
        return _snap(fvalue, _FADER_STEP)
    if key in _EQ_GAIN_KEYS or _is_geq_band_key(key):
        return _snap(fvalue, _EQ_GAIN_STEP)
    if key in _FREQ_KEYS:
        return _snap(fvalue, _EQ_FREQ_STEP)
    if key in _PREAMP_KEYS:
        return _snap(fvalue, _PREAMP_STEP)

    return value  # no rule — pass through unchanged


def normalize_tree(obj: Any) -> Any:
    """Recursively normalize a parsed YAML structure."""
    if isinstance(obj, dict):
        return {
            k: (
                normalize_tree(v)
                if isinstance(v, (dict, list))
                else _normalize_value(k, v)
            )
            for k, v in obj.items()
        }
    if isinstance(obj, list):
        return [normalize_tree(item) for item in obj]
    return obj


# ---------------------------------------------------------------------------
# YAML round-trip helpers
# ---------------------------------------------------------------------------


def _load_yaml(path: Path) -> Any:
    return yaml.safe_load(path.read_text())


def _dump_yaml(data: Any, path: Path) -> None:
    """Write normalized YAML, preserving float formatting."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        yaml.dump(data, default_flow_style=False, allow_unicode=True, sort_keys=False)
    )


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def normalize_file(src: Path, dst: Path) -> None:
    """Normalize a single YAML DSL file and write the result to dst."""
    data = _load_yaml(src)
    normalized = normalize_tree(data)
    _dump_yaml(normalized, dst)


def normalize_directory(src_dir: Path, dst_dir: Path) -> list[Path]:
    """Normalize all YAML files under src_dir, mirroring the tree at dst_dir.

    Returns the list of output files written.
    """
    written: list[Path] = []
    for src in sorted(src_dir.rglob("*.yaml")):
        rel = src.relative_to(src_dir)
        dst = dst_dir / rel
        normalize_file(src, dst)
        written.append(dst)
    return written
