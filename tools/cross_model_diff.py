"""Cross-model diff: for firmware of the same brand & same size class,
histogram where the byte differences concentrate. Reveals which region is
model-specific (parameters) vs shared (common firmware).
"""
import os, csv, re
from collections import Counter, defaultdict

REPO = r'C:\Users\ni\Doubao\chats\2026-12-07\new-chat-10\repo_lens_focus\lumix-focus-speed-research-on-full-frame-lens'
FW = os.path.join(REPO, 'firmware')
BUCKET = 8192

groups = defaultdict(list)
for brand in sorted(os.listdir(FW)):
    bd = os.path.join(FW, brand)
    if not os.path.isdir(bd): continue
    for model in sorted(os.listdir(bd)):
        md = os.path.join(bd, model)
        if not os.path.isdir(md): continue
        for f in sorted(os.listdir(md)):
            if f.lower().endswith('.plf'):
                p = os.path.join(md, f)
                sz = os.path.getsize(p)
                groups[(brand, sz)].append((model, p))

print('groups (brand,size) with >=2 members:')
sel = [(k, v) for k, v in groups.items() if len(v) >= 2 and k[1] > 200000]
for k, v in sorted(sel, key=lambda x: -len(x[1])):
    print(f'  {k[0]:10s} {k[1]:>10,}  n={len(v)}')

rows = []
for (brand, sz), members in sel:
    base_model, base_p = members[0]
    b = open(base_p, 'rb').read()
    if len(members) < 2: continue
    cand_model, cand_p = members[1]
    c = open(cand_p, 'rb').read()
    n = min(len(b), len(c))
    same = 0
    diff_buckets = Counter()
    for off in range(0, n, BUCKET):
        seg_b = b[off:off+BUCKET]
        seg_c = c[off:off+BUCKET]
        d = sum(1 for x, y in zip(seg_b, seg_c) if x != y)
        if d == 0:
            same += len(seg_b)
        else:
            diff_buckets[off] += d
    print(f'\n=== {brand} {sz:,}: {base_model} vs {cand_model}')
    print(f'    identical bytes: {same:,} / {n:,} = {same/n*100:.1f}%')
    top = diff_buckets.most_common(8)
    print('    hottest diff buckets:')
    for off, cnt in top:
        print(f'      @{off:>9,} ({off/sz*100:5.1f}%) diff={cnt:,}')
    for off in range(0, n, BUCKET):
        d = sum(1 for x, y in zip(b[off:off+BUCKET], c[off:off+BUCKET]) if x != y)
        rows.append([brand, sz, base_model, cand_model, off, len(b[off:off+BUCKET]),
                     round(d/BUCKET*100, 1), 'DIFF' if d else 'SAME'])

with open(os.path.join(REPO, 'data', 'cross_model_diff.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.writer(fh); w.writerow(['brand','size','base_model','cmp_model','offset','size','diff_pct','flag'])
    w.writerows(rows)
print('\nrows', len(rows))
