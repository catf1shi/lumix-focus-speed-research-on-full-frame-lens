"""Parse the tuning-item dictionary inside panasonic lens firmware.

Observed record pattern (S-E2470, region ~0x7xxx-0x9xxx):
    short_name \\0 [pad] [4B value/float] [2B id] ... long_name(tun*/tuc*) \\0 00 00 00 <seq>
We dump every printable token in the region with its following 8 bytes, then classify.
"""
import os, re, struct, csv
from collections import Counter

REPO = r'C:\Users\ni\Doubao\chats\2026-12-07\new-chat-10\repo_lens_focus\lumix-focus-speed-research-on-full-frame-lens'
FW = os.path.join(REPO, 'firmware', 'panasonic')

TOKEN = re.compile(rb'[A-Za-z_][A-Za-z0-9_]{2,47}')

def is_float(v):
    f = struct.unpack('<f', struct.pack('<I', v))[0]
    return f, (abs(f) > 1e-6 and abs(f) < 1e6 and f == f)

rows = []
per_model = {}
for model in sorted(os.listdir(FW)):
    md = os.path.join(FW, model)
    if not os.path.isdir(md): continue
    plf = [f for f in os.listdir(md) if f.lower().endswith('.plf')]
    if not plf: continue
    d = open(os.path.join(md, plf[0]), 'rb').read()
    items = []

    for m in TOKEN.finditer(d):
        name = m.group().decode()
        start, end = m.start(), m.end()
        # require NUL-terminated
        if end >= len(d) or d[end] != 0:
            continue
        nxt = d[end+1:end+9]
        if len(nxt) < 8: continue
        w0 = struct.unpack('<I', nxt[0:4])[0]
        w1 = struct.unpack('<I', nxt[4:8])[0]
        fl, ok = is_float(w0)
        kind = 'FLOAT_VALUE' if ok else ('SEQ' if w0 < 0x10000 and w1 < 0x10000 else 'PTR/OTHER')
        tun = bool(re.match(r'^[A-Z]?t(u|un)\w|^[A-Z][tu]\w?_', name) and
                   re.search(r'(tun|tuc|Tun|Tuc)', name))
        items.append([model, start, name, kind, w0, w1,
                      round(fl, 6) if ok else '', 'TUNING' if tun or '_tbl' in name else ''])
        rows.append(items[-1])

    per_model[model] = len(items)
    tuning = {it[2] for it in items if it[7] == 'TUNING'}
    floats = [it for it in items if it[3] == 'FLOAT_VALUE']
    print(f'{model:10s} tokens={len(items):3d} tuning_items={len(tuning):3d} float_values={len(floats):3d}')

with open(os.path.join(REPO, 'data', 'tuning_items.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.writer(fh)
    w.writerow(['model', 'offset', 'name', 'next_kind', 'word0', 'word1', 'word0_float', 'class'])
    w.writerows(rows)

# cross-model tuning item comparison
tun_sets = {}
for model in sorted(per_model):
    tun_sets[model] = {it[2] for it in rows if it[0] == model and it[7] == 'TUNING'}
if tun_sets:
    common = set.intersection(*tun_sets.values())
    print(f'\ntuning items shared by all {len(tun_sets)} samples: {len(common)}')
    for s in sorted(common)[:40]:
        print('   ', s)
    only = {m: sorted(v - common) for m, v in tun_sets.items()}
    for m in sorted(only):
        if only[m]:
            print(f'  {m} only: {", ".join(only[m][:8])}')

print('\ntotal rows', len(rows))
