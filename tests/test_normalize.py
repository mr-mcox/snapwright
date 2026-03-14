"""Tests for the DSL value normalizer.

TDD contract: these tests encode the quantization rules from the brief.
The normalizer is tested at the normalize_tree() level (domain logic) and
via normalize_file() for the file I/O path.
"""

import textwrap

import yaml

from snapwright.normalize import _is_geq_band_key, _snap, normalize_file, normalize_tree

# ---------------------------------------------------------------------------
# _snap — basic quantization primitive
# ---------------------------------------------------------------------------


class TestSnap:
    def test_rounds_to_nearest_step(self):
        assert _snap(0.38, 1.0) == 0.0
        assert _snap(0.55, 1.0) == 1.0
        assert _snap(-0.43, 1.0) == 0.0
        assert _snap(-0.93, 1.0) == -1.0

    def test_half_step_rounds_to_nearest_even_or_away_from_zero(self):
        # Python's round() uses banker's rounding; just assert it's one of the
        # two legal candidates — the exact tie-breaking is not contractual.
        assert _snap(0.5, 1.0) in (0.0, 1.0)

    def test_sentinel_passes_through(self):
        assert _snap(-144.0, 1.0) == -144.0
        assert _snap(-144.0, 0.5) == -144.0

    def test_no_negative_zero(self):
        assert _snap(-0.06, 1.0) == 0.0
        result = _snap(-0.06, 1.0)
        assert result == 0.0 and not (result < 0)

    def test_eq_gain_step(self):
        assert _snap(-0.3, 0.5) == -0.5
        assert _snap(0.7, 0.5) == 0.5
        assert _snap(-4.1, 0.5) == -4.0

    def test_freq_step(self):
        assert _snap(101.7, 5.0) == 100.0
        assert _snap(213.4, 5.0) == 215.0
        assert _snap(197.1423645, 5.0) == 195.0
        assert _snap(1795.374634, 5.0) == 1795.0

    def test_preamp_step(self):
        assert _snap(45.5, 0.5) == 45.5
        assert _snap(38.0, 0.5) == 38.0


# ---------------------------------------------------------------------------
# _is_geq_band_key
# ---------------------------------------------------------------------------


class TestGeqBandKey:
    def test_bare_integer_strings(self):
        for k in [
            "20",
            "25",
            "31",
            "40",
            "50",
            "63",
            "80",
            "100",
            "125",
            "160",
            "200",
            "250",
            "315",
            "400",
            "500",
            "630",
            "800",
        ]:
            assert _is_geq_band_key(k), k

    def test_kilo_style_strings(self):
        for k in [
            "1k",
            "1k25",
            "1k6",
            "2k",
            "2k5",
            "3k15",
            "4k",
            "5k",
            "6k3",
            "8k",
            "10k",
            "12k5",
            "16k",
            "20k",
        ]:
            assert _is_geq_band_key(k), k

    def test_trim(self):
        assert _is_geq_band_key("TRIM")

    def test_non_geq_keys(self):
        for k in ["freq", "gain", "fdr", "fader", "threshold", "attack", "release"]:
            assert not _is_geq_band_key(k), k


# ---------------------------------------------------------------------------
# normalize_tree — field routing
# ---------------------------------------------------------------------------


class TestNormalizeTree:
    # --- faders and levels (1.0 dB step) ---

    def test_fader_key(self):
        result = normalize_tree({"fader": -0.13})
        assert result["fader"] == 0.0

    def test_fdr_key(self):
        result = normalize_tree({"fdr": -0.42969})
        assert result["fdr"] == 0.0

    def test_lvl_key(self):
        result = normalize_tree({"lvl": -0.08})
        assert result["lvl"] == 0.0

    def test_send_level_in_nested_dict(self):
        data = {"sends": {"vocals": -0.35, "drums": -5.5}}
        result = normalize_tree(data)
        # sends values are dict values keyed by bus name — not matched by field name,
        # so they pass through. The normalization applies to *key* names, not positions.
        # Send values are reached when wrapped as {"lvl": v} inside Wing send dicts.
        # In musician DSL, sends: {name: float} — the bus-name key won't match any rule.
        assert result["sends"]["vocals"] == -0.35  # no rule for arbitrary bus name keys
        assert result["sends"]["drums"] == -5.5

    def test_fader_sentinel_preserved(self):
        result = normalize_tree({"fader": -144.0})
        assert result["fader"] == -144.0

    def test_fdr_sentinel_preserved(self):
        result = normalize_tree({"fdr": -144.0})
        assert result["fdr"] == -144.0

    # --- EQ gain (0.5 dB step) ---

    def test_eq_band_gain(self):
        data = {"bands": [{"freq": 197.1, "gain": -0.3, "q": 1.411}]}
        result = normalize_tree(data)
        assert result["bands"][0]["gain"] == -0.5

    def test_shelf_gain(self):
        data = {"high_shelf": {"gain": -4.1, "freq": 8313.4}}
        result = normalize_tree(data)
        assert result["high_shelf"]["gain"] == -4.0

    def test_geq_band_near_flat(self):
        # FX13 GEQ placeholder — small values are noise
        data = {"31": -0.25, "1k6": -0.75, "8k": -0.5, "20": 0}
        result = normalize_tree(data)
        assert result["31"] == 0.0
        assert result["1k6"] == -1.0
        assert result["8k"] == -0.5
        assert result["20"] == 0.0

    # --- EQ / filter frequencies (5 Hz step) ---

    def test_eq_band_freq(self):
        data = {"freq": 197.1423645}
        result = normalize_tree(data)
        assert result["freq"] == 195.0

    def test_hpf_freq(self):
        data = {"hpf_freq": 101.7}
        result = normalize_tree(data)
        assert result["hpf_freq"] == 100.0

    def test_lpf_freq(self):
        data = {"lpf_freq": 1090.3}
        result = normalize_tree(data)
        assert result["lpf_freq"] == 1090.0

    def test_soul_eq_params_pass_through(self):
        # lmf, hmf, lf, hf are unitless band-position indices (1-8 scale), not Hz.
        # They must not be quantized.
        data = {"lmf": 5.7, "hmf": 2.9, "lf": 2.0, "hf": 8.0}
        result = normalize_tree(data)
        assert result["lmf"] == 5.7
        assert result["hmf"] == 2.9
        assert result["lf"] == 2.0
        assert result["hf"] == 8.0

    # --- Preamp gain (0.5 dB step) ---

    def test_preamp_gain(self):
        data = {"preamp_gain": 45.5}
        result = normalize_tree(data)
        assert result["preamp_gain"] == 45.5  # already on grid

    def test_preamp_gain_with_noise(self):
        data = {"preamp_gain": 45.3}
        result = normalize_tree(data)
        assert result["preamp_gain"] == 45.5

    # --- Pass-through (no rule) ---

    def test_threshold_passes_through(self):
        result = normalize_tree({"threshold": -18.5})
        assert result["threshold"] == -18.5

    def test_attack_passes_through(self):
        result = normalize_tree({"attack": 10})
        assert result["attack"] == 10

    def test_release_passes_through(self):
        result = normalize_tree({"release": 199.4})
        assert result["release"] == 199.4

    def test_fx_param_passes_through(self):
        # FX algorithm internal params
        result = normalize_tree({"lxo": 205.1351776, "dcy": 1.3, "diff": 45})
        assert result["lxo"] == 205.1351776
        assert result["dcy"] == 1.3

    def test_boolean_passes_through(self):
        result = normalize_tree({"on": True, "hpf_on": False})
        assert result["on"] is True
        assert result["hpf_on"] is False

    def test_string_passes_through(self):
        result = normalize_tree({"model": "LA", "name": "Anna"})
        assert result["model"] == "LA"

    # --- Nesting ---

    def test_deeply_nested(self):
        data = {
            "processing": {
                "eq": {
                    "on": True,
                    "bands": [{"freq": 559.6, "gain": -9.3, "q": 5.09}],
                    "high_shelf": {"gain": -0.7, "freq": 10096.1},
                }
            }
        }
        result = normalize_tree(data)
        eq = result["processing"]["eq"]
        assert eq["bands"][0]["freq"] == 560.0
        assert eq["bands"][0]["gain"] == -9.5
        assert eq["bands"][0]["q"] == 5.09  # q passes through
        assert eq["high_shelf"]["gain"] == -0.5  # -0.7 → -0.5 (nearest 0.5)
        assert eq["high_shelf"]["freq"] == 10095.0

    def test_infrastructure_bus_faders(self):
        """Key regression: bus faders with Wing encoding noise snap to
        correct integer."""
        data = {
            "buses": {
                "1": {"fdr": -0.42969},
                "2": {"fdr": -0.38086},
                "3": {"fdr": -0.92773},
                "4": {"fdr": 0.55664},
                "6": {"fdr": 2.23633},
            }
        }
        result = normalize_tree(data)
        buses = result["buses"]
        assert buses["1"]["fdr"] == 0.0, f"got {buses['1']['fdr']}"
        assert buses["2"]["fdr"] == 0.0, f"got {buses['2']['fdr']}"
        assert buses["3"]["fdr"] == -1.0, f"got {buses['3']['fdr']}"
        assert buses["4"]["fdr"] == 1.0, f"got {buses['4']['fdr']}"
        assert buses["6"]["fdr"] == 2.0, f"got {buses['6']['fdr']}"


# ---------------------------------------------------------------------------
# normalize_file — file I/O
# ---------------------------------------------------------------------------


class TestNormalizeFile:
    def test_writes_normalized_yaml(self, tmp_path):
        src = tmp_path / "test.yaml"
        dst = tmp_path / "out" / "test.yaml"
        src.write_text(
            textwrap.dedent("""\
            name: Anna
            fader: -0.13
            preamp_gain: 45.5
            processing:
              eq:
                on: true
                bands:
                  - freq: 559.6
                    gain: -9.3
                    q: 5.09
        """)
        )
        normalize_file(src, dst)
        assert dst.exists()
        result = yaml.safe_load(dst.read_text())
        assert result["fader"] == 0.0
        assert result["preamp_gain"] == 45.5
        assert result["processing"]["eq"]["bands"][0]["freq"] == 560.0
        assert result["processing"]["eq"]["bands"][0]["gain"] == -9.5
        assert result["processing"]["eq"]["bands"][0]["q"] == 5.09  # passes through

    def test_creates_parent_dirs(self, tmp_path):
        src = tmp_path / "src.yaml"
        dst = tmp_path / "a" / "b" / "c" / "dst.yaml"
        src.write_text("fdr: 0.0\n")
        normalize_file(src, dst)
        assert dst.exists()

    def test_sentinel_preserved_in_file(self, tmp_path):
        src = tmp_path / "s.yaml"
        dst = tmp_path / "d.yaml"
        src.write_text("fader: -144.0\n")
        normalize_file(src, dst)
        result = yaml.safe_load(dst.read_text())
        assert result["fader"] == -144.0
