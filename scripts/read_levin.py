import json
with open('/Users/mcox/Documents/Wing Backup/2026-04-26/Sunday Starters/Levin.snap') as f:
    data = json.load(f)

channels = data['ae_data']['ch']
print("=== CHANNEL LAYOUT ===")
for ch_num in [str(i) for i in range(1, 41)]:
    ch = channels.get(ch_num, {})
    name = ch.get('name', '')
    src_conn = ch.get('in', {}).get('conn', {})
    fdr = ch.get('fdr', '?')
    grp = src_conn.get('grp', 'OFF')
    if name or grp != 'OFF':
        print("CH%s: name=%-22r fdr=%-12s src=%s" % (ch_num.rjust(2), name, str(fdr), src_conn))

print()
print("=== INPUTS (A group) ===")
inputs = data['ae_data']['io']['in']
for inp_key in sorted(inputs.keys()):
    inp_val = inputs[inp_key]
    if isinstance(inp_val, dict) and inp_val.get('name'):
        print("  %s: name=%-20r g=%s" % (inp_key, inp_val['name'], inp_val.get('g','?')))
