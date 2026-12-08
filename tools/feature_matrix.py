"""Per-lens functional/communication capability matrix from plaintext symbol strings."""
import csv, os, re
from collections import defaultdict, Counter

REPO = r'C:\Users\ni\Doubao\chats\2026-12-07\new-chat-10\repo_lens_focus\lumix-focus-speed-research-on-full-frame-lens'

KW = ['OIS', 'DFD', 'AF', 'FOCUS', 'ZOOM', 'IRIS', 'APERTURE', 'FOCAL', 'MOTOR', 'DRIVE',
      'GAIN', 'TBL', 'TABLE', 'COEF', 'CORR', 'DIST', 'DEPTH', 'PHASE', 'LENS', 'BODY',
      'COM', 'ENC', 'DEC', 'POSI', 'PULSE', 'ENCODER', 'HALL', 'MAGNET', 'TEMP', 'THERM',
      'STALL', 'LIMIT', 'ZERO', 'ORIGIN', 'INIT', 'CALIB', 'ADJ', 'SPI', 'UART', 'I2C',
      'CAN', 'CMD', 'SYNC', 'PPS', 'POWER', 'SLEEP', 'WAKE', 'RESET', 'BOOT', 'UPDATE']

mat = defaultdict(lambda: defaultdict(int))   # (brand,model) -> kw -> count
raw = defaultdict(list)
models = []

for r in csv.DictReader(open(os.path.join(REPO, 'data', 'strings_by_lens.csv'), encoding='utf-8-sig')):
    key = (r['brand'], r['model'])
    if key not in models: models.append(key)
    s = r['string']
    if len(s) > 80: continue
    for k in KW:
        if k in s:
            mat[key][k] += 1
            if len(raw[(key, k)]) < 3:
                raw[(key, k)].append(s)

# write matrix
with open(os.path.join(REPO, 'data', 'feature_matrix.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.writer(fh)
    w.writerow(['brand', 'model'] + KW)
    for key in models:
        w.writerow([key[0], key[1]] + [mat[key][k] for k in KW])

# per-brand presence rate
print('=== keyword presence: how many lenses (of N) mention it ===')
brand_models = defaultdict(list)
for b, m in models: brand_models[b].append((b, m))
print('%-10s %5s ' % ('kw', 'N') + ''.join('%-12s' % b for b in brand_models))
for k in KW:
    line = '%-10s ' % k
    for b in brand_models:
        lst = brand_models[b]
        n = sum(1 for key in lst if mat[key][k])
        line += '%-12s' % f'{n}/{len(lst)}'
    print(line)

print('\n=== panasonic: most functional-model strings ===')
seen = set()
for (b, m), kws in sorted(mat.items()):
    if b != 'panasonic': continue
    for k in ('OIS', 'FOCUS', 'ZOOM', 'IRIS', 'MOTOR', 'GAIN', 'TBL', 'COEF', 'CORR', 'ADJ', 'CALIB', 'ENC'):
        for s in raw.get(((b, m), k), []):
            tag = (s)
            if tag in seen: continue
            seen.add(tag)
            if re.search(r'[A-Za-z]{4,}', s) and not s.startswith('LENS-UPDATE') and len(s) < 46:
                print(f'  {m:10s} {k:6s} {s}')
print('\ntotal distinct filtered strings:', len(seen))
