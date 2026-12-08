"""Communication-layer analysis: which header bytes are protocol constants vs per-lens
identity, plus the comm channel symbol inventory.
"""
import csv, os, re
from collections import Counter, defaultdict

REPO = r'C:\Users\ni\Doubao\chats\2026-12-07\new-chat-10\repo_lens_focus\lumix-focus-speed-research-on-full-frame-lens'

rows = list(csv.DictReader(open(os.path.join(REPO, 'data', 'lens_full_analysis.csv'), encoding='utf-8-sig')))

# ---------- A. header byte matrix per brand ----------
def bytes_of(hexstr, n=112):
    hexstr = (hexstr or '').strip()
    vals = []
    for i in range(0, min(len(hexstr), n * 2), 2):
        try: vals.append(int(hexstr[i:i+2], 16))
        except Exception: vals.append(None)
    return vals

matrix = []
summary = {}
for brand in ('panasonic', 'sigma', 'leica', 'samyang', 'viltrox'):
    mem = [r for r in rows if r['brand'] == brand]
    if not mem: continue
    maxlen = max(len(bytes_of(r['header_hex'])) for r in mem)
    const_pos, var_pos = [], []
    for off in range(maxlen):
        vals = [bytes_of(r['header_hex'])[off] if off < len(bytes_of(r['header_hex'])) else None for r in mem]
        vals = [v for v in vals if v is not None]
        if not vals: continue
        c = Counter(vals)
        top, cnt = c.most_common(1)[0]
        pct = cnt / len(vals) * 100
        cls = 'CONST' if pct == 100 else ('DOMINANT' if pct >= 90 else 'VARIES')
        matrix.append([brand, f'0x{off:02X}', len(vals), f'{top:02X}' if top is not None else '',
                       f'{pct:.0f}', len(c), cls])
        if cls == 'CONST': const_pos.append(off)
        elif cls == 'VARIES': var_pos.append(off)
    summary[brand] = (len(mem), const_pos, var_pos, maxlen)

print('=== header: constant vs varying offsets ===')
for brand, (n, const, var, mx) in summary.items():
    print(f'{brand:10s} n={n:<3d} scanned=0x00-0x{mx-1:02X}  CONST={len(const)}  VARIES={len(var)}')
    print(f'           CONST : {", ".join(f"0x{o:02X}" for o in const[:40])}')
    print(f'           VARIES: {", ".join(f"0x{o:02X}" for o in var[:40])}')

with open(os.path.join(REPO, 'data', 'header_byte_matrix.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.writer(fh); w.writerow(['brand', 'offset', 'n_models', 'dominant_value', 'dominant_pct', 'distinct_values', 'class'])
    w.writerows(matrix)

# ---------- B. identity triple ----------
ident = []
for r in rows:
    ident.append([r['brand'], r['model'], r['f18'], r['model_id'], r['name_string'].strip(),
                  os.path.basename(r['file']), r['bytes']])
with open(os.path.join(REPO, 'data', 'lens_identity.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.writer(fh); w.writerow(['brand', 'model', 'struct_const_f18', 'model_id_dec', 'name_string', 'file', 'bytes'])
    w.writerows(ident)

# ---------- C. comm channel symbols ----------
COMM_KW = ['BLCOM', 'CMD', 'UART', 'SPI', 'TRANS', 'LATCH', 'EXP1', 'EXP2', 'OIS',
           'COM', 'CAN', 'I2C', 'MBX', 'DTQ', 'FLG', 'SEM', 'TSK', 'CYC', 'SUB',
           'SERIAL', 'SYNC', 'CLK', 'BAUD', 'PROTO', 'LENS', 'BODY', 'CAMERA']
sym = defaultdict(Counter)
samples = defaultdict(list)
for r in csv.DictReader(open(os.path.join(REPO, 'data', 'strings_by_lens.csv'), encoding='utf-8-sig')):
    s = r['string']
    if len(s) > 64: continue
    for k in COMM_KW:
        if k in s:
            sym[(r['brand'], k)][s] += 1
            if (r['brand'], s) not in samples and len(samples[(r['brand'], s)]) < 1:
                samples[(r['brand'], s)] = [r['model'], r['offset']]

print('\n=== comm keyword hit counts per brand ===')
brands = ['panasonic', 'sigma', 'leica', 'samyang', 'viltrox']
print('%-10s' % 'kw' + ''.join('%-12s' % b for b in brands))
for k in COMM_KW:
    tot = sum(len(sym[(b, k)]) for b in brands)
    if tot >= 2:
        print('%-10s' % k + ''.join('%-12d' % len(sym[(b, k)]) for b in brands))

print('\n=== named comm symbols (panasonic first) ===')
for b in brands:
    for k in ('BLCOM', 'CMD', 'UART', 'SPI', 'TRANS', 'LATCH', 'EXP1', 'OIS'):
        for s, c in sym[(b, k)].most_common(6):
            print(f'  [{b:9s}] {k:6s} {s[:60]:60s} x{c}')

with open(os.path.join(REPO, 'data', 'comm_symbols.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.writer(fh); w.writerow(['brand', 'keyword', 'symbol', 'count'])
    for (b, k), c in sorted(sym.items()):
        for s, n in c.most_common():
            w.writerow([b, k, s, n])
print('\nrows: header', len(matrix), 'identity', len(ident), 'symbols', sum(len(v) for v in sym.values()))
