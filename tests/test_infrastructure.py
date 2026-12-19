"""Tests for infrastructure DSL — schema, renderer, and firmware patch.

TDD contract: each test encodes a behavior that the infrastructure renderer
must provide. The integration diff against james-2025-12-14.snap is what
drives *what* to test; these unit tests are the *contract*.
"""



from snapwright.wing.defaults import snap_template

# ---------------------------------------------------------------------------
# Firmware patch — Q values
# ---------------------------------------------------------------------------

# Wing factory reset (Init.snap) uses Q=0.997970223 for all EQ bands.
# All real-world snapshots use Q=1.411322355 (≈ √2). This is a firmware
# version difference; snap_template() must patch it globally.

_INIT_Q = 0.997970223
_PATCHED_Q = 1.411322355  # ≈ √2, standard Wing default in current firmware
_INIT_DYNSC_Q = 1.995881796
_PATCHED_DYNSC_Q = 1.411322355


def _all_bus_eq_q(snap: dict) -> set[float]:
    """Collect all float EQ Q values across all buses."""
    result = set()
    for bus in snap["ae_data"]["bus"].values():
        for k, v in bus.get("eq", {}).items():
            if "q" in k and isinstance(v, float):
                result.add(v)
    return result


def _all_ch_eq_q(snap: dict) -> set[float]:
    """Collect all float EQ Q values across all channels."""
    result = set()
    for ch in snap["ae_data"]["ch"].values():
        for k, v in ch.get("eq", {}).items():
            if "q" in k and isinstance(v, float):
                result.add(round(v, 6))
    return result


class TestFirmwarePatch:
    """snap_template() must apply firmware-level corrections
    beyond Init.snap defaults."""

    def test_bus_eq_q_patched_to_sqrt2(self):
        """Bus EQ Q values (lq, 1q-6q) should be patched to sqrt2 on configured buses.

        Exception: bus 8 was never configured by the operator; the firmware patch
        skips it entirely, so Init.snap Q values (0.997970223) stand naturally.
        hq (high-shelf Q) is never patched on any bus.
        """
        snap = snap_template()
        # Buses 1-7 and 9-16 should have patched parametric Q
        for bus_num in ["1", "2", "6", "9", "13", "16"]:
            bus_eq = snap["ae_data"]["bus"][bus_num]["eq"]
            for k, v in bus_eq.items():
                _parametric = ("lq", "1q", "2q", "3q", "4q", "5q", "6q")
                if k in _parametric and isinstance(v, float):
                    assert abs(v - _PATCHED_Q) < 0.01, (
                        f"bus.{bus_num}.eq.{k}={v}, expected ~{_PATCHED_Q}"
                    )
        # Bus 8 EQ Q stays at Init default (firmware patch skips bus 8)
        bus8_eq = snap["ae_data"]["bus"]["8"]["eq"]
        for k in ("lq", "1q"):
            v = bus8_eq.get(k)
            if v is not None:
                assert abs(v - _INIT_Q) < 0.01, (
                    f"bus.8.eq.{k}={v}, expected Init default ~{_INIT_Q}"
                )

    def test_main_eq_q_patched(self):
        """main.3 parametric EQ Q (no infrastructure EQ config) should be
        patched to sqrt2.

        hq (high-shelf Q) is never patched. main.1 has a fully configured EQ via
        infrastructure.yaml with deliberate per-band Q values; not tested here.
        """
        snap = snap_template()
        main3_eq = snap["ae_data"]["main"]["3"]["eq"]
        for k, v in main3_eq.items():
            if k in ("lq", "1q", "2q", "3q", "4q", "5q", "6q") and isinstance(v, float):
                assert abs(v - _PATCHED_Q) < 0.01, (
                    f"main.3.eq.{k}={v} not patched; expected ~{_PATCHED_Q}"
                )

    def test_bus_dynsc_q_patched(self):
        """Bus dynsc.q should be ~sqrt2 for configured buses.

        Exception: bus 8 was never configured; the firmware patch skips it,
        so dynsc.q stays at Init default naturally.
        """
        snap = snap_template()
        for bus_num, bus in snap["ae_data"]["bus"].items():
            if bus_num == "8":
                continue  # bus 8 deliberately keeps Init dynsc.q
            dynsc_q = bus.get("dynsc", {}).get("q")
            if dynsc_q is not None:
                assert abs(dynsc_q - _PATCHED_DYNSC_Q) < 0.01, (
                    f"bus.{bus_num}.dynsc.q = {dynsc_q}, expected ≈ {_PATCHED_DYNSC_Q}"
                )

    def test_cfg_mon_eq_q_patched(self):
        """cfg.mon EQ Q values (init: 1.995881796) should be patched to sqrt2."""
        _CFG_MON_Q_INIT = 1.995881796
        snap = snap_template()
        for mon_num, mon in snap["ae_data"]["cfg"].get("mon", {}).items():
            for k, v in mon.get("eq", {}).items():
                if "q" in k and isinstance(v, float):
                    assert abs(v - _PATCHED_Q) < 0.01, (
                        f"cfg.mon.{mon_num}.eq.{k} = {v}, expected ≈ {_PATCHED_Q}"
                    )


# ---------------------------------------------------------------------------
# Infrastructure sections — these tests are written before the renderer exists.
# They describe what snap_template() must produce after infrastructure is applied.
# ---------------------------------------------------------------------------

class TestInfrastructureDCA:
    """Only the active FX DCA differs from Init."""

    def test_only_dca5_is_declared(self):
        dca = snap_template()["ae_data"]["dca"]
        assert dca["5"]["name"] == "FX"
        assert dca["5"]["fdr"] == 0
        for i in [1, 2, 3, 4, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16]:
            assert dca[str(i)]["name"] == ""
            assert dca[str(i)]["fdr"] == -144


class TestInfrastructureMGRP:
    """Only monitor and worship mute groups differ from Init."""

    def test_only_monitor_and_worship_mute_groups_are_declared(self):
        mgrp = snap_template()["ae_data"]["mgrp"]
        for i in range(1, 7):
            assert mgrp[str(i)]["name"] == f"MGRP.{i}"
            assert mgrp[str(i)]["mute"] is False
        assert mgrp["7"] == {"name": "Monitors", "mute": False}
        assert mgrp["8"] == {"name": "Worshp", "mute": True}


class TestInfrastructureFX:
    """FX slot models must come from infrastructure.yaml (pass-through schema)."""

    def test_fx1_vplate(self):
        snap = snap_template()
        fx1 = snap["ae_data"]["fx"]["1"]
        assert fx1["mdl"] == "V-PLATE"
        assert fx1["fxmix"] == 5

    def test_fx2_vss3_church(self):
        snap = snap_template()
        fx2 = snap["ae_data"]["fx"]["2"]
        assert fx2["mdl"] == "VSS3"
        assert fx2.get("preset") == "Church"

    def test_fx5_vss3_ballad(self):
        snap = snap_template()
        fx5 = snap["ae_data"]["fx"]["5"]
        assert fx5["mdl"] == "VSS3"
        assert fx5.get("preset") == "Ballad Vocal Hall"

    def test_fx6_tapdl(self):
        snap = snap_template()
        fx6 = snap["ae_data"]["fx"]["6"]
        assert fx6["mdl"] == "TAP-DL"

    def test_fx7_returns_to_init_default(self):
        fx7 = snap_template()["ae_data"]["fx"]["7"]
        assert fx7 == {"mdl": "NONE", "fxmix": 100}

    def test_fx10_deesser_handheld(self):
        """FX10: DE-S2 deesser for ch37 Handheld — params verbatim from James ref."""
        snap = snap_template()
        fx10 = snap["ae_data"]["fx"]["10"]
        assert fx10["mdl"] == "DE-S2"
        assert fx10["lo"] == 29
        assert fx10["hi"] == 35
        assert fx10["gdr"] == "f"  # female voice
        assert fx10["fxmix"] == 100

    def test_fx11_deesser_headset(self):
        """FX11: DE-S2 deesser for ch38 Headset — different tuning from FX10."""
        snap = snap_template()
        fx11 = snap["ae_data"]["fx"]["11"]
        assert fx11["mdl"] == "DE-S2"
        assert fx11["lo"] == 19
        assert fx11["hi"] == 37
        assert fx11["gdr"] == "m"  # male voice
        assert fx11["fxmix"] == 100

    def test_fx13_geq_placeholder(self):
        """FX13: near-flat STD GEQ on main — placeholder pending room tuning."""
        snap = snap_template()
        fx13 = snap["ae_data"]["fx"]["13"]
        assert fx13["mdl"] == "GEQ"
        assert fx13["type"] == "STD"
        assert fx13["fxmix"] == 100
        assert fx13["1k6"] == -0.75  # most prominent non-zero band in James reference


class TestInfrastructureBuses:
    """Bus names, dynamics model, and routing must come from infrastructure.yaml."""

    def test_active_bus_layout(self):
        snap = snap_template()
        expected = {
            "1": "DRUMS",
            "2": "Instruments/House",
            "3": "Instruments/Stream",
            "4": "Vocals",
            "5": "Monitor/1",
            "6": "Monitor/2",
            "7": "Monitor/3",
            "8": "Monitor/4",
        }
        actual = {key: snap["ae_data"]["bus"][key]["name"] for key in expected}
        assert actual == expected
    def test_mix_buses_sbus_dynamics(self):
        snap = snap_template()
        for i in range(1, 5):
            dyn = snap["ae_data"]["bus"][str(i)]["dyn"]
            assert dyn["mdl"] == "SBUS", f"bus.{i}.dyn.mdl={dyn['mdl']}, expected SBUS"
            assert dyn["on"] is True, f"bus.{i}.dyn.on should be True"
    def test_monitor_buses_do_not_route_to_mains(self):
        snap = snap_template()
        for i in range(5, 9):
            bus = snap["ae_data"]["bus"][str(i)]
            assert bus["main"]["1"]["on"] is False
            assert bus["main"]["2"]["lvl"] == -144

    def test_monitor_buses_belong_only_to_monitor_mute_group(self):
        snap = snap_template()
        for i in range(5, 9):
            assert snap["ae_data"]["bus"][str(i)]["tags"] == "#M7"

    def test_retired_buses_keep_safe_init_identity_and_routing(self):
        snap = snap_template()
        for i in range(12, 17):
            bus = snap["ae_data"]["bus"][str(i)]
            assert bus["name"] == ""
            assert bus["tags"] == ""
            assert bus["main"]["1"]["on"] is True
            assert bus["main"]["2"]["on"] is False
    def test_bus1_post_insert_fx1(self):
        snap = snap_template()
        postins = snap["ae_data"]["bus"]["1"]["postins"]
        assert postins["ins"] == "FX1"
        assert postins["on"] is True

    def test_fx_return_main_levels_and_sends(self):
        snap = snap_template()
        for i in range(9, 12):
            bus = snap["ae_data"]["bus"][str(i)]
            assert abs(bus["main"]["1"]["lvl"]) <= 0.1
            assert bus["main"]["2"]["lvl"] == -10
            assert all(not send["on"] for send in bus["send"].values())


class TestInfrastructureMain:
    """Main outputs must be configured from infrastructure.yaml."""

    def test_main1_name_and_icon(self):
        snap = snap_template()
        m1 = snap["ae_data"]["main"]["1"]
        assert m1["name"] == "HOUSE"
        assert m1["icon"] == 509
        assert m1["led"] is False

    def test_main2_name_and_icon(self):
        snap = snap_template()
        m2 = snap["ae_data"]["main"]["2"]
        assert m2["name"] == "STREAM"
        assert m2["icon"] == 606
        assert m2["led"] is False

    def test_main1_dynamics_76la(self):
        snap = snap_template()
        dyn = snap["ae_data"]["main"]["1"]["dyn"]
        assert dyn["mdl"] == "76LA"
        assert dyn["on"] is True
        assert dyn["ratio"] == "20"

    def test_main2_dynamics_76la(self):
        snap = snap_template()
        dyn = snap["ae_data"]["main"]["2"]["dyn"]
        assert dyn["mdl"] == "76LA"
        assert dyn["on"] is True

    def test_main3_led_false(self):
        snap = snap_template()
        assert snap["ae_data"]["main"]["3"]["led"] is False


class TestInfrastructureCfg:
    """ae_data.cfg settings from infrastructure.yaml."""

    def test_talkback_assigned_to_ch40(self):
        snap = snap_template()
        assert snap["ae_data"]["cfg"]["talk"]["assign"] == "CH40"

    def test_talkback_targets_monitor_buses_5_to_8(self):
        talk_a = snap_template()["ae_data"]["cfg"]["talk"]["A"]
        for bus in range(5, 9):
            assert talk_a[f"B{bus}"] is True
        for bus in range(13, 17):
            assert talk_a[f"B{bus}"] is False
        assert talk_a["busdim"] == 20

    def test_mon_dim_zero(self):
        """cfg.mon.1 and mon.2 dim and pfldim must be 0 (not Init.snap's 20/12)."""
        snap = snap_template()
        for mon_key in ("1", "2"):
            mon = snap["ae_data"]["cfg"]["mon"][mon_key]
            assert mon["dim"] == 0, f"cfg.mon.{mon_key}.dim={mon['dim']}, expected 0"
            assert mon["pfldim"] == 0, (
                f"cfg.mon.{mon_key}.pfldim={mon['pfldim']}, expected 0"
            )

    def test_mon1_src_main2(self):
        """cfg.mon.1 source should be MAIN.2 (headphones monitor stream)."""
        snap = snap_template()
        assert snap["ae_data"]["cfg"]["mon"]["1"]["src"] == "MAIN.2"

    def test_rta_settings(self):
        snap = snap_template()
        rta = snap["ae_data"]["cfg"]["rta"]
        assert rta["eqdecay"] == "SLOW"
        assert rta["rtadecay"] == "SLOW"
        assert rta["rtasrc"] == 65
        assert rta["rtaauto"] is False
        assert rta["eqgain"] == -5


class TestFirmwarePatchAuxMtx:
    """aux and mtx EQ Q and dynsc.q must be patched to sqrt2."""

    def test_aux_eq_q_patched(self):
        """aux parametric EQ Q values must be patched (hq IS patched for aux)."""
        snap = snap_template()
        for aux_num, aux in snap["ae_data"].get("aux", {}).items():
            for k, v in aux.get("eq", {}).items():
                if k in ("1q", "2q", "lq") and isinstance(v, float):
                    assert abs(v - _PATCHED_Q) < 0.01, (
                        f"aux.{aux_num}.eq.{k}={v}, expected ~{_PATCHED_Q}"
                    )

    def test_aux_hq_patched(self):
        """aux hq (high-shelf Q) IS patched — unlike buses where it's left alone."""
        snap = snap_template()
        for aux_num, aux in snap["ae_data"].get("aux", {}).items():
            hq = aux.get("eq", {}).get("hq")
            if isinstance(hq, float):
                assert abs(hq - _PATCHED_Q) < 0.01, (
                    f"aux.{aux_num}.eq.hq={hq}, expected ~{_PATCHED_Q}"
                )

    def test_mtx_eq_q_patched(self):
        """mtx parametric EQ Q values must be patched (hq NOT patched for mtx)."""
        snap = snap_template()
        for mtx_num, mtx in snap["ae_data"].get("mtx", {}).items():
            for k, v in mtx.get("eq", {}).items():
                if k in ("1q", "2q", "lq") and isinstance(v, float):
                    assert abs(v - _PATCHED_Q) < 0.01, (
                        f"mtx.{mtx_num}.eq.{k}={v}, expected ~{_PATCHED_Q}"
                    )

    def test_mtx_hq_not_patched(self):
        """mtx hq stays at Init default — same pattern as buses."""
        snap = snap_template()
        for mtx_num, mtx in snap["ae_data"].get("mtx", {}).items():
            hq = mtx.get("eq", {}).get("hq")
            if isinstance(hq, float):
                assert abs(hq - _INIT_Q) < 0.01, (
                    f"mtx.{mtx_num}.eq.hq={hq}, expected Init default ~{_INIT_Q}"
                )

    def test_aux_dynsc_q_patched(self):
        snap = snap_template()
        for aux_num, aux in snap["ae_data"].get("aux", {}).items():
            q = aux.get("dynsc", {}).get("q")
            if q is not None and isinstance(q, float):
                assert abs(q - _PATCHED_DYNSC_Q) < 0.01, (
                    f"aux.{aux_num}.dynsc.q={q}, expected ~{_PATCHED_DYNSC_Q}"
                )

    def test_mtx_dynsc_q_patched(self):
        snap = snap_template()
        for mtx_num, mtx in snap["ae_data"].get("mtx", {}).items():
            q = mtx.get("dynsc", {}).get("q")
            if q is not None and isinstance(q, float):
                assert abs(q - _PATCHED_DYNSC_Q) < 0.01, (
                    f"mtx.{mtx_num}.dynsc.q={q}, expected ~{_PATCHED_DYNSC_Q}"
                )


class TestOutputRouting:
    """Physical output routing (io.out) derived from infrastructure.yaml outputs: keys.

    Renderer derives Wing-native {grp, in} from context:
    - mains: grp=MAIN, in=main_num (one slot per main; mains 3+ masked in diff)
    - monitor buses: grp=BUS, in=bus_num*2-1 (Wing's L-channel virtual index)
    """
    def _io_out(self, snap: dict) -> dict:
        return snap["ae_data"]["io"]["out"]
        """mains.1 outputs: A: 1 → {grp: MAIN, in: 1}"""
        io_out = self._io_out(snap_template())
        assert io_out["A"]["1"] == {"grp": "MAIN", "in": 1}
    def test_main2_to_stage_box_a2(self):
        """mains.2 outputs: A: 2 → {grp: MAIN, in: 2}"""
        io_out = self._io_out(snap_template())
        assert io_out["A"]["2"] == {"grp": "MAIN", "in": 2}
    def test_monitor_buses_route_to_existing_stage_box_destinations(self):
        """Moving monitors changes bus sources, not physical output destinations."""
        io_out = self._io_out(snap_template())
        assert io_out["A"]["3"] == {"grp": "BUS", "in": 9}
        assert io_out["A"]["4"] == {"grp": "BUS", "in": 11}
        assert io_out["A"]["5"] == {"grp": "BUS", "in": 13}
        assert io_out["A"]["6"] == {"grp": "BUS", "in": 15}

    def test_p16_drums_monitor_routes_to_bus8(self):
        """The P16 Drums Mon slot follows monitor_4 to physical bus 8."""
        io_out = self._io_out(snap_template())
        assert io_out["A"]["48"] == {"grp": "BUS", "in": 15}


class TestAuxDefaults:
    """AUX structural defaults and infrastructure settings."""

    def test_aux1_name(self):
        snap = snap_template()
        assert snap["ae_data"]["aux"]["1"]["name"] == "USB 1/2"

    def test_aux_send_modes_post_for_non_monitor_buses(self):
        """Aux sends use POST except for the four physical monitor buses."""
        snap = snap_template()
        for aux_num, aux in snap["ae_data"].get("aux", {}).items():
            send = aux.get("send", {})
            non_monitors = [str(i) for i in range(1, 17) if i not in range(5, 9)]
            for bus in non_monitors:
                if bus in send:
                    mode = send[bus].get("mode")
                    assert mode == "POST", (
                        f"aux.{aux_num}.send.{bus}.mode={mode!r}, expected POST"
                    )

    def test_aux_send_modes_pre_for_buses_5_to_8(self):
        """Aux sends to physical monitor buses 5-8 use PRE mode."""
        snap = snap_template()
        for aux_num, aux in snap["ae_data"].get("aux", {}).items():
            send = aux.get("send", {})
            for bus in ["5", "6", "7", "8"]:
                if bus in send:
                    mode = send[bus].get("mode")
                    assert mode == "PRE", (
                        f"aux.{aux_num}.send.{bus}.mode={mode!r}, expected PRE"
                    )

    def test_aux_main_outputs_off(self):
        """All aux channels must have all main outputs off."""
        snap = snap_template()
        for aux_num, aux in snap["ae_data"].get("aux", {}).items():
            for out_key, out_cfg in aux.get("main", {}).items():
                assert out_cfg.get("on") is False, (
                    f"aux.{aux_num}.main.{out_key}.on should be False"
                )


# ---------------------------------------------------------------------------
# Bus and main faders
# ---------------------------------------------------------------------------


class TestInfrastructureBusFaders:
    """Active buses have intentional starts; retired buses keep Init defaults."""

    def test_active_bus_faders_are_not_at_init_floor(self):
        snap = snap_template()
        for i in range(1, 9):
            fdr = snap["ae_data"]["bus"][str(i)]["fdr"]
            assert fdr > -10, f"bus.{i}.fdr={fdr}, expected active starting level"

    def test_retired_bus_faders_keep_init_default(self):
        snap = snap_template()
        for i in range(12, 17):
            assert snap["ae_data"]["bus"][str(i)]["fdr"] == 0.0


class TestInfrastructureMainFaders:
    """Main output faders must be set from infrastructure.yaml."""

    def test_main1_fader_not_at_init_floor(self):
        snap = snap_template()
        assert snap["ae_data"]["main"]["1"]["fdr"] > -144

    def test_main2_fader_not_at_init_floor(self):
        snap = snap_template()
        assert snap["ae_data"]["main"]["2"]["fdr"] > -144

    def test_main1_fader(self):
        snap = snap_template()
        assert abs(snap["ae_data"]["main"]["1"]["fdr"] - (-35.42969)) < 0.01

    def test_main2_fader(self):
        snap = snap_template()
        assert abs(snap["ae_data"]["main"]["2"]["fdr"] - 0.54688) < 0.01

    def test_main3_keeps_init_floor(self):
        """Main 3 is not infrastructure-managed — keeps Init -144."""
        snap = snap_template()
        assert snap["ae_data"]["main"]["3"]["fdr"] == -144.0


# ---------------------------------------------------------------------------
# Stream output routing — io.out.AUX and io.out.USB
# ---------------------------------------------------------------------------


class TestStreamOutputRouting:
    """AUX and USB physical outputs must route to MAIN.3/MAIN.4 (stream stereo pair).

    James.snap reference:
      io.out.AUX.1 = {grp: MAIN, in: 3}  — stream L
      io.out.AUX.2 = {grp: MAIN, in: 4}  — stream R
      io.out.USB.1 = {grp: MAIN, in: 3}  — stream L
      io.out.USB.2 = {grp: MAIN, in: 4}  — stream R

    These are infrastructure-level (same for all teams); expressed as
    mains.3.outputs and mains.4.outputs in infrastructure.yaml.
    """

    def _io_out(self) -> dict:
        return snap_template()["ae_data"]["io"]["out"]

    def test_aux1_routes_to_main3(self):
        """AUX physical output slot 1 must carry MAIN.3 (stream L)."""
        io_out = self._io_out()
        assert io_out["AUX"]["1"] == {"grp": "MAIN", "in": 3}

    def test_aux2_routes_to_main4(self):
        """AUX physical output slot 2 must carry MAIN.4 (stream R)."""
        io_out = self._io_out()
        assert io_out["AUX"]["2"] == {"grp": "MAIN", "in": 4}

    def test_usb1_routes_to_main3(self):
        """USB output slot 1 must carry MAIN.3 (stream L)."""
        io_out = self._io_out()
        assert io_out["USB"]["1"] == {"grp": "MAIN", "in": 3}

    def test_usb2_routes_to_main4(self):
        """USB output slot 2 must carry MAIN.4 (stream R)."""
        io_out = self._io_out()
        assert io_out["USB"]["2"] == {"grp": "MAIN", "in": 4}

    def test_aux3_and_above_remain_off(self):
        """AUX slots 3+ must remain OFF (not routed)."""
        io_out = self._io_out()
        for slot in ["3", "4"]:
            assert io_out["AUX"][slot] == {"grp": "OFF", "in": 1}

    def test_usb3_and_above_remain_off(self):
        """USB slots 3+ must remain OFF (not routed)."""
        io_out = self._io_out()
        for slot in ["3", "4"]:
            assert io_out["USB"][slot] == {"grp": "OFF", "in": 1}


# ---------------------------------------------------------------------------
# Control surface -- ce_data.layer and ce_data.user
# ---------------------------------------------------------------------------


class TestControlSurfaceLayer:
    """ce_data.layer: surface section sel values and USER1 bank strip content."""

    def _layer(self, snap: dict) -> dict:
        return snap["ce_data"]["layer"]

    def test_right_sel_user1(self):
        """R section must have sel=6 (USER1 page selected)."""
        assert self._layer(snap_template())["R"]["sel"] == 6

    def test_left_sel_user1(self):
        """L section must have sel=6 (USER1 page selected)."""
        assert self._layer(snap_template())["L"]["sel"] == 6

    def test_center_sel_main(self):
        """C section must have sel=2 (MAIN page selected)."""
        assert self._layer(snap_template())["C"]["sel"] == 2

    def test_right_user1_strip1_handheld(self):
        """R USER1 strip 1 must be CH 37 (Handheld)."""
        bank = self._layer(snap_template())["R"]["6"]
        assert bank["1"] == {"type": "CH", "i": 37, "dst": 1}

    def test_right_user1_strip2_headset(self):
        """R USER1 strip 2 must be CH 38 (Headset)."""
        bank = self._layer(snap_template())["R"]["6"]
        assert bank["2"] == {"type": "CH", "i": 38, "dst": 1}

    def test_right_user1_strip3_stream(self):
        """R USER1 strip 3 must be BUS 18 (STREAM main output)."""
        bank = self._layer(snap_template())["R"]["6"]
        assert bank["3"] == {"type": "BUS", "i": 18, "dst": 1}

    def test_right_user1_strip4_house(self):
        """R USER1 strip 4 must be BUS 17 (HOUSE main output)."""
        bank = self._layer(snap_template())["R"]["6"]
        assert bank["4"] == {"type": "BUS", "i": 17, "dst": 1}

    def test_right_user1_strips_5_to_16_off(self):
        """R USER1 strips 5-16 must be OFF."""
        bank = self._layer(snap_template())["R"]["6"]
        for i in range(5, 17):
            assert bank[str(i)]["type"] == "OFF", f"Strip {i} should be OFF"


class TestControlSurfaceUserBanks:
    """ce_data.user: user layer bank content loaded from sidecar JSON files."""

    def _user(self, snap: dict) -> dict:
        return snap["ce_data"]["user"]

    def test_layer1_monitors_enc_mode(self):
        """Layer 1 strip 1 enc must be SSND (monitor send level)."""
        layer1 = self._user(snap_template())["1"]
        assert layer1["1"]["enc"]["mode"] == "SSND"
        assert layer1["1"]["enc"]["send"] == "BUS5"

    def test_layer1_monitors_all_four_strips(self):
        """Layer 1 has four send controls for monitor buses 5-8."""
        layer1 = self._user(snap_template())["1"]
        for i, bus in enumerate(["BUS5", "BUS6", "BUS7", "BUS8"], start=1):
            actual = layer1[str(i)]["enc"]["send"]
            assert actual == bus, (
                f"Layer 1 strip {i} enc.send={actual}, expected {bus}"
            )

    def test_layer2_vocals_lead_vox(self):
        """Layer 2 strip 1 enc must be FDR on ch 25 (Lead Vox)."""
        layer2 = self._user(snap_template())["2"]
        assert layer2["1"]["enc"]["mode"] == "FDR"
        assert layer2["1"]["enc"]["ch"] == 25

    def test_layer2_retired_back_vox_control_is_off(self):
        strip = self._user(snap_template())["2"]["2"]
        assert strip["enc"]["mode"] == "OFF"
        assert strip["bu"]["mode"] == "OFF"
        assert strip["bd"]["mode"] == "OFF"

    def test_layer3_fx_sends_delay(self):
        """Layer 3 strip 1 enc must be SSND to BUS9 (Delay/Slap)."""
        layer3 = self._user(snap_template())["3"]
        assert layer3["1"]["enc"]["mode"] == "SSND"
        assert layer3["1"]["enc"]["send"] == "BUS9"

    def test_layer3_retired_back_vox_control_is_off(self):
        strip = self._user(snap_template())["3"]["4"]
        assert strip["enc"]["mode"] == "OFF"
        assert strip["bu"]["mode"] == "OFF"
        assert strip["bd"]["mode"] == "OFF"

    def test_layer4_dca_fx(self):
        """Layer 4 strip 1 enc must be DCA mode for FX DCA."""
        layer4 = self._user(snap_template())["4"]
        assert layer4["1"]["enc"]["mode"] == "DCA"
        assert layer4["1"]["enc"]["dca"] == "FX"


class TestInfraChannels:
    """Infrastructure channels (ch37 Handheld, ch38 Headset).

    These channels are defined in infrastructure.yaml infra_channels: and rendered
    from musician files during every render_assembly() call, regardless of whether
    the team assembly mentions them.  snap_template() provides name stubs only;
    full EQ/dynamics/routing are applied by _render_infra_channels in renderer.py.
    """

    # Full config is applied during render_assembly() via _render_infra_channels.
    # snap_template() does not apply infra channel EQ/dynamics; only names/routing
    # are set. Use James assembly as the test vehicle.

    def test_ch37_name(self):
        assert self._rendered()["ae_data"]["ch"]["37"]["name"] == "Handheld"

    def test_ch38_name(self):
        assert self._rendered()["ae_data"]["ch"]["38"]["name"] == "Headset"

    def test_ordinary_channel_omitted_main_on_does_not_reach_house(self):
        assert self._rendered()["ae_data"]["ch"]["1"]["main"]["1"]["on"] is False

    def test_direct_main_infrastructure_channels_remain_enabled(self):
        channels = self._rendered()["ae_data"]["ch"]
        for ch_num in ["37", "38", "39"]:
            assert channels[ch_num]["main"]["1"]["on"] is True

    # Use James assembly as the test vehicle.
    @staticmethod
    def _rendered():
        from snapwright.dsl.renderer import render_assembly
        return render_assembly("data/dsl/teams/james/assembly.yaml")

    def test_ch37_eq_applied(self):
        """Handheld EQ must be on after assembly render (musician file eq.on=True)."""
        assert self._rendered()["ae_data"]["ch"]["37"]["eq"]["on"] is True

    def test_ch38_eq_applied(self):
        """Headset EQ must be on after assembly render."""
        assert self._rendered()["ae_data"]["ch"]["38"]["eq"]["on"] is True

    def test_ch37_input_routing(self):
        """Handheld must be routed to stage-box A slot 32 after assembly render."""
        conn = self._rendered()["ae_data"]["ch"]["37"]["in"]["conn"]
        assert conn["grp"] == "A"
        assert conn["in"] == 32

    def test_ch38_input_routing(self):
        """Headset must be routed to stage-box A slot 31 after assembly render."""
        conn = self._rendered()["ae_data"]["ch"]["38"]["in"]["conn"]
        assert conn["grp"] == "A"
        assert conn["in"] == 31

    def test_ch37_stage_box_label(self):
        """Stage box slot A.32 must have Handheld label and preamp gain."""
        slot = self._rendered()["ae_data"]["io"]["in"]["A"]["32"]
        assert slot["name"] == "Handheld"
        assert abs(slot["g"] - 30.5) < 0.01

    def test_ch38_stage_box_label(self):
        """Stage box slot A.31 must have Headset label and preamp gain."""
        slot = self._rendered()["ae_data"]["io"]["in"]["A"]["31"]
        assert slot["name"] == "Headset"
        assert abs(slot["g"] - 35.5) < 0.01


class TestLocalInputLabels:
    """io.in.LCL slots for infrastructure channels must have name, icon, and
    preamp gain written by _apply_local_input_labels.

    ch39 (Computer) → LCL slot 4
    ch40 (Talkback) → LCL slot 1

    LCL.1.name renders as 'TALKBACK' (infrastructure-authoritative); existing
    snapshots carry 'Matthew' — accepted drift.
    """

    def test_lcl4_computer_name(self):
        snap = snap_template()
        assert snap["ae_data"]["io"]["in"]["LCL"]["4"]["name"] == "Computer"

    def test_lcl4_computer_icon(self):
        snap = snap_template()
        assert snap["ae_data"]["io"]["in"]["LCL"]["4"]["icon"] == 605

    def test_lcl4_computer_gain(self):
        snap = snap_template()
        assert snap["ae_data"]["io"]["in"]["LCL"]["4"]["g"] == 15

    def test_lcl1_talkback_name(self):
        snap = snap_template()
        assert snap["ae_data"]["io"]["in"]["LCL"]["1"]["name"] == "TALKBACK"

    def test_lcl1_talkback_icon(self):
        snap = snap_template()
        assert snap["ae_data"]["io"]["in"]["LCL"]["1"]["icon"] == 604

    def test_lcl1_talkback_gain(self):
        snap = snap_template()
        assert snap["ae_data"]["io"]["in"]["LCL"]["1"]["g"] == 42.5

    def test_other_lcl_slots_unmodified(self):
        """Slots 2 and 3 must keep Init.snap defaults (drift, not infrastructure)."""
        snap = snap_template()
        lcl = snap["ae_data"]["io"]["in"]["LCL"]
        for slot in ["2", "3"]:
            assert lcl[slot]["name"] == "", f"LCL[{slot}] name should be empty"
            assert lcl[slot]["g"] == 0, f"LCL[{slot}] gain should be 0"
