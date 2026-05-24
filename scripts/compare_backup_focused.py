#!/usr/bin/env python3
"""Focused comparison: meaningful diffs only (no float noise)."""
import json

rendered = json.load(open('data/dsl/teams/james/james-team.snap'))
backup = json.load(open('/Users/mcox/Documents/Wing Backup/2026-04-26/Sunday Starters/James.snap'))

r_ae = rendered['ae_data']
b_ae = backup['ae_data']

FLOAT_NOISE_KEYS = {'dynsc.q', 'gatesc.q', 'eq.lq', 'eq.hq', 'gate.rel'}
FLOAT_NOISE_SUFFIXES = ('f', 'q')  # eq.1f, eq.2q, flt.lcf, flt.hcf, peq.Xq, etc.

def is_float_noise(path, rv, bv):
    """Return True if this diff is just floating-point rounding noise."""
    key = path.split('.')[-1]
    if not (isinstance(rv, (int, float)) and isinstance(bv, (int, float))):
        return False
    if abs(float(rv) - float(bv)) < 0.1:
        return True
    return False

def compare_dict(r_dict, b_dict, path=""):
    diffs = []
    all_keys = set(r_dict.keys()) | set(b_dict.keys())
    for k in sorted(all_keys):
        rv = r_dict.get(k)
        bv = b_dict.get(k)
        full_path = f"{path}.{k}" if path else k
        if isinstance(rv, dict) and isinstance(bv, dict):
            diffs.extend(compare_dict(rv, bv, full_path))
        elif rv != bv:
            if not is_float_noise(full_path, rv, bv):
                diffs.append((full_path, rv, bv))
    return diffs

all_ch = sorted(set(r_ae['ch'].keys()) | set(b_ae['ch'].keys()), key=lambda x: int(x))

# ── 1. Channels in backup but missing/empty in rendered ──
print("=" * 80)
print("1. CHANNELS PRESENT IN BACKUP BUT MISSING FROM ASSEMBLY")
print("=" * 80)
for ch in all_ch:
    r = r_ae['ch'].get(ch, {})
    b = b_ae['ch'].get(ch, {})
    r_name = r.get('name', '')
    b_name = b.get('name', '')
    if b_name and not r_name:
        b_fdr = b.get('fdr', '---')
        b_mute = b.get('mute', False)
        print(f"  ch{int(ch):02d}: '{b_name}'  fdr={b_fdr}  muted={b_mute}")

# ── 2. Fader differences on matched channels ──
print()
print("=" * 80)
print("2. FADER DIFFERENCES ON MATCHED CHANNELS (>0.5 dB)")
print("=" * 80)
for ch in all_ch:
    r = r_ae['ch'].get(ch, {})
    b = b_ae['ch'].get(ch, {})
    r_name = r.get('name', '')
    b_name = b.get('name', '')
    if not r_name or not b_name:
        continue
    r_fdr = r.get('fdr')
    b_fdr = b.get('fdr')
    if r_fdr is not None and b_fdr is not None and abs(r_fdr - b_fdr) > 0.5:
        print(f"  ch{int(ch):02d} {r_name}: rendered={r_fdr:.2f}  backup={b_fdr:.2f}  delta={b_fdr-r_fdr:+.2f}")

# ── 3. Mute state differences ──
print()
print("=" * 80)
print("3. MUTE DIFFERENCES ON MATCHED CHANNELS")
print("=" * 80)
for ch in all_ch:
    r = r_ae['ch'].get(ch, {})
    b = b_ae['ch'].get(ch, {})
    r_name = r.get('name', '')
    b_name = b.get('name', '')
    if not r_name or not b_name:
        continue
    r_mute = r.get('mute', False)
    b_mute = b.get('mute', False)
    if r_mute != b_mute:
        print(f"  ch{int(ch):02d} {r_name}: rendered mute={r_mute}  backup mute={b_mute}")

# ── 4. Send level differences (non-trivial) ──
print()
print("=" * 80)
print("4. SEND DIFFERENCES (on/off or level >1 dB) — GROUPED BY SEND")
print("=" * 80)
send_diffs_by_bus = {}
for ch in all_ch:
    r = r_ae['ch'].get(ch, {})
    b = b_ae['ch'].get(ch, {})
    name = r.get('name') or b.get('name', '')
    if not name:
        continue
    r_sends = r.get('send', {})
    b_sends = b.get('send', {})
    all_send_keys = set(r_sends.keys()) | set(b_sends.keys())
    for sk in sorted(all_send_keys):
        rs = r_sends.get(sk, {})
        bs = b_sends.get(sk, {})
        r_lvl = rs.get('lvl') if isinstance(rs, dict) else rs
        b_lvl = bs.get('lvl') if isinstance(bs, dict) else bs
        r_on  = rs.get('on') if isinstance(rs, dict) else None
        b_on  = bs.get('on') if isinstance(bs, dict) else None
        lvl_diff = (r_lvl is not None and b_lvl is not None and abs(float(r_lvl) - float(b_lvl)) > 1.0)
        on_diff = (r_on != b_on and r_on is not None and b_on is not None)
        if lvl_diff or on_diff:
            if sk not in send_diffs_by_bus:
                send_diffs_by_bus[sk] = []
            send_diffs_by_bus[sk].append((ch, name, r_lvl, b_lvl, r_on, b_on))

for bus_key in sorted(send_diffs_by_bus.keys(), key=lambda x: (x.isdigit(), x)):
    entries = send_diffs_by_bus[bus_key]
    print(f"\n  Send → {bus_key}:")
    for ch, name, r_lvl, b_lvl, r_on, b_on in entries:
        on_note = f"  on: {r_on}→{b_on}" if r_on != b_on else ""
        lvl_note = f"  lvl: {r_lvl}→{b_lvl}" if r_lvl != b_lvl else ""
        print(f"    ch{int(ch):02d} {name:<22}{on_note}{lvl_note}")

# ── 5. Routing / tap-point differences ──
print()
print("=" * 80)
print("5. ROUTING DIFFERENCES (input source, ptap, main send on/off)")
print("=" * 80)
for ch in all_ch:
    r = r_ae['ch'].get(ch, {})
    b = b_ae['ch'].get(ch, {})
    name = r.get('name') or b.get('name', '')
    if not name:
        continue
    # ptap
    r_ptap = r.get('ptap')
    b_ptap = b.get('ptap')
    if r_ptap != b_ptap:
        print(f"  ch{int(ch):02d} {name}: ptap {r_ptap!r} → {b_ptap!r}")
    # main send on
    r_main = r.get('main', {})
    b_main = b.get('main', {})
    for mk in sorted(set(r_main.keys()) | set(b_main.keys())):
        rm = r_main.get(mk, {})
        bm = b_main.get(mk, {})
        r_on = rm.get('on') if isinstance(rm, dict) else None
        b_on = bm.get('on') if isinstance(bm, dict) else None
        r_lvl = rm.get('lvl') if isinstance(rm, dict) else None
        b_lvl = bm.get('lvl') if isinstance(bm, dict) else None
        if r_on != b_on:
            print(f"  ch{int(ch):02d} {name}: main.{mk}.on {r_on} → {b_on}")
        if r_lvl is not None and b_lvl is not None and abs(float(r_lvl)-float(b_lvl)) > 0.5:
            print(f"  ch{int(ch):02d} {name}: main.{mk}.lvl {r_lvl:.2f} → {b_lvl:.2f}")

# ── 6. Bus differences ──
print()
print("=" * 80)
print("6. BUS DIFFERENCES")
print("=" * 80)
all_bus = sorted(set(r_ae['bus'].keys()) | set(b_ae['bus'].keys()), key=lambda x: int(x))
for bus in all_bus:
    r = r_ae['bus'].get(bus, {})
    b = b_ae['bus'].get(bus, {})
    name = r.get('name') or b.get('name', '')
    if not name:
        continue
    diffs = compare_dict(r, b)
    for path, rv, bv in diffs:
        print(f"  bus{int(bus):02d} ({name}): {path}  {rv!r} → {bv!r}")

# ── 7. DCA differences ──
print()
print("=" * 80)
print("7. DCA DIFFERENCES")
print("=" * 80)
all_dca = sorted(set(r_ae['dca'].keys()) | set(b_ae['dca'].keys()), key=lambda x: int(x))
for dca in all_dca:
    r = r_ae['dca'].get(dca, {})
    b = b_ae['dca'].get(dca, {})
    name = r.get('name') or b.get('name', '')
    if not name:
        continue
    r_fdr = r.get('fdr', -144)
    b_fdr = b.get('fdr', -144)
    if abs(r_fdr - b_fdr) > 0.5:
        print(f"  dca{int(dca):02d} ({name}): fdr {r_fdr:.2f} → {b_fdr:.2f}  delta={b_fdr-r_fdr:+.2f}")

# ── 8. Processing differences (non-float) ──
print()
print("=" * 80)
print("8. PROCESSING DIFFERENCES (EQ/dynamics on/off, non-float settings)")
print("=" * 80)
PROC_KEYS = {'dyn', 'gate', 'eq', 'peq', 'flt'}
for ch in all_ch:
    r = r_ae['ch'].get(ch, {})
    b = b_ae['ch'].get(ch, {})
    name = r.get('name') or b.get('name', '')
    if not name:
        continue
    for section in ['dyn', 'gate', 'eq', 'flt']:
        rs = r.get(section, {})
        bs = b.get(section, {})
        if not isinstance(rs, dict) or not isinstance(bs, dict):
            continue
        diffs = compare_dict(rs, bs, section)
        for path, rv, bv in diffs:
            # Skip Q and freq float noise already handled
            last = path.split('.')[-1]
            if last.endswith('q') or last.endswith('f') or last.endswith('hcf') or last.endswith('lcf'):
                continue
            if isinstance(rv, float) and isinstance(bv, float) and abs(rv-bv) < 0.5:
                continue
            print(f"  ch{int(ch):02d} {name}: {path}  {rv!r} → {bv!r}")
