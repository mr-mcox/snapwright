#!/usr/bin/env python3
"""Compare rendered James snapshot vs Wing backup James.snap."""
import json
from pathlib import Path

rendered = json.load(open('data/dsl/teams/james/james-team.snap'))
backup = json.load(open('/Users/mcox/Documents/Wing Backup/2026-04-26/Sunday Starters/James.snap'))

r_ae = rendered['ae_data']
b_ae = backup['ae_data']


def fmt_fdr(v):
    return f"{v:.2f}" if v is not None else "---"


def compare_dict(r_dict, b_dict, path=""):
    diffs = []
    all_keys = set(r_dict.keys()) | set(b_dict.keys())
    for k in sorted(all_keys):
        rv = r_dict.get(k)
        bv = b_dict.get(k)
        if isinstance(rv, dict) and isinstance(bv, dict):
            diffs.extend(compare_dict(rv, bv, f"{path}.{k}" if path else k))
        elif rv != bv:
            # Skip tiny float noise
            if isinstance(rv, float) and isinstance(bv, float) and abs(rv - bv) < 0.02:
                continue
            diffs.append((f"{path}.{k}" if path else k, rv, bv))
    return diffs


# ── Channels ──
print("=" * 88)
print("CHANNELS")
print("=" * 88)
print(f"{'Ch':>3}  {'Rendered name':<22} {'Backup name':<22}  {'R fdr':>8}  {'B fdr':>8}  Flags")
print("-" * 88)

all_ch = sorted(set(r_ae['ch'].keys()) | set(b_ae['ch'].keys()), key=lambda x: int(x))
for ch in all_ch:
    r = r_ae['ch'].get(ch, {})
    b = b_ae['ch'].get(ch, {})
    r_name = r.get('name', '')
    b_name = b.get('name', '')
    if not r_name and not b_name:
        continue
    r_fdr = r.get('fdr')
    b_fdr = b.get('fdr')
    notes = []
    if r_name != b_name:
        notes.append('NAME')
    if r_fdr is not None and b_fdr is not None and abs(r_fdr - b_fdr) > 0.5:
        notes.append(f'fdr({r_fdr:.1f}→{b_fdr:.1f})')
    elif r_fdr is None and b_fdr is not None:
        notes.append(f'fdr(---→{b_fdr:.1f})')
    elif r_fdr is not None and b_fdr is None:
        notes.append(f'fdr({r_fdr:.1f}→---)')
    r_mute = r.get('mute')
    b_mute = b.get('mute')
    if r_mute != b_mute:
        notes.append(f'mute({r_mute}→{b_mute})')
    note_str = ', '.join(notes)
    print(f"ch{int(ch):02d}  {r_name:<22} {b_name:<22}  {fmt_fdr(r_fdr):>8}  {fmt_fdr(b_fdr):>8}  {note_str}")

# ── Buses ──
print()
print("=" * 88)
print("BUSES")
print("=" * 88)
print(f"{'Bus':>5}  {'Rendered name':<22} {'Backup name':<22}  {'R fdr':>8}  {'B fdr':>8}  Flags")
print("-" * 88)

all_bus = sorted(set(r_ae['bus'].keys()) | set(b_ae['bus'].keys()), key=lambda x: int(x))
for bus in all_bus:
    r = r_ae['bus'].get(bus, {})
    b = b_ae['bus'].get(bus, {})
    r_name = r.get('name', '')
    b_name = b.get('name', '')
    r_fdr = r.get('fdr')
    b_fdr = b.get('fdr')
    notes = []
    if r_name != b_name:
        notes.append('NAME')
    if r_fdr is not None and b_fdr is not None and abs(r_fdr - b_fdr) > 0.5:
        notes.append(f'fdr({r_fdr:.1f}→{b_fdr:.1f})')
    print(f"bus{int(bus):02d}  {r_name:<22} {b_name:<22}  {fmt_fdr(r_fdr):>8}  {fmt_fdr(b_fdr):>8}  {note_str if False else ', '.join(notes)}")

# ── DCAs ──
print()
print("=" * 88)
print("DCAs")
print("=" * 88)
print(f"{'DCA':>5}  {'Rendered name':<22} {'Backup name':<22}  {'R fdr':>8}  {'B fdr':>8}  Flags")
print("-" * 88)

all_dca = sorted(set(r_ae['dca'].keys()) | set(b_ae['dca'].keys()), key=lambda x: int(x))
for dca in all_dca:
    r = r_ae['dca'].get(dca, {})
    b = b_ae['dca'].get(dca, {})
    r_name = r.get('name', '')
    b_name = b.get('name', '')
    r_fdr = r.get('fdr')
    b_fdr = b.get('fdr')
    notes = []
    if r_name != b_name:
        notes.append('NAME')
    if r_fdr is not None and b_fdr is not None and abs(r_fdr - b_fdr) > 0.5:
        notes.append(f'fdr({r_fdr:.1f}→{b_fdr:.1f})')
    elif r_fdr is None and b_fdr is not None:
        notes.append(f'fdr(---→{b_fdr:.1f})')
    elif r_fdr is not None and b_fdr is None:
        notes.append(f'fdr({r_fdr:.1f}→---)')
    r_mute = r.get('mute')
    b_mute = b.get('mute')
    if r_mute != b_mute:
        notes.append(f'mute({r_mute}→{b_mute})')
    note_str = ', '.join(notes)
    if r_name or b_name:
        print(f"dca{int(dca):02d}  {r_name:<22} {b_name:<22}  {fmt_fdr(r_fdr):>8}  {fmt_fdr(b_fdr):>8}  {note_str}")

# ── Deep channel diffs (send levels, processing) ──
print()
print("=" * 88)
print("DEEP CHANNEL DIFFS (fader, sends, processing, routing) — first 80 diffs")
print("=" * 88)

total_diffs = []
for ch in all_ch:
    r = r_ae['ch'].get(ch, {})
    b = b_ae['ch'].get(ch, {})
    if not r.get('name') and not b.get('name'):
        continue
    name = r.get('name') or b.get('name')
    diffs = compare_dict(r, b)
    for path, rv, bv in diffs:
        total_diffs.append((f"ch{int(ch):02d}({name})", path, rv, bv))

for item in total_diffs[:80]:
    ch_label, path, rv, bv = item
    print(f"  {ch_label:<20} {path:<40} rendered={rv!r:<20} backup={bv!r}")

if len(total_diffs) > 80:
    print(f"  ... and {len(total_diffs) - 80} more channel diffs")

# ── Bus deep diffs ──
print()
print("=" * 88)
print("DEEP BUS DIFFS")
print("=" * 88)

bus_diffs = []
for bus in all_bus:
    r = r_ae['bus'].get(bus, {})
    b = b_ae['bus'].get(bus, {})
    if not r.get('name') and not b.get('name'):
        continue
    name = r.get('name') or b.get('name')
    diffs = compare_dict(r, b)
    for path, rv, bv in diffs:
        bus_diffs.append((f"bus{int(bus):02d}({name})", path, rv, bv))

for item in bus_diffs[:40]:
    label, path, rv, bv = item
    print(f"  {label:<20} {path:<40} rendered={rv!r:<20} backup={bv!r}")

if len(bus_diffs) > 40:
    print(f"  ... and {len(bus_diffs) - 40} more bus diffs")

# ── Summary ──
print()
print("=" * 88)
print("SUMMARY")
print("=" * 88)
named_ch_r = [ch for ch in r_ae['ch'].values() if ch.get('name')]
named_ch_b = [ch for ch in b_ae['ch'].values() if ch.get('name')]
print(f"  Rendered: {len(named_ch_r)} named channels, {len(total_diffs)} field-level channel diffs")
print(f"  Backup:   {len(named_ch_b)} named channels, {len(bus_diffs)} field-level bus diffs")
