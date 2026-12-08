"""For each size-class group, compute per-4KB-window 'agreement' across all members.
High agreement => shared skeleton (same platform code/tables).
Low agreement  => per-model parameters.
Also dump printable strings per file.
"""
import os, csv, re
from collections import defaultdict

REPO = r'C:\Users\ni\Doubao\chats\2026-12-07\new-chat-10\repo_lens_focus\lumix-focus-speed-research-on-full-frame-lens'
FW = os.path.join(REPO, 'firmware')
B = 4096

groups = defaultdict(list)
strings_rows = []

for brand in sorted(os.listdir(FW)):
    bd = os.path.join(FW, brand)
    if not os.path.isdir(bd): continue
    for model in sorted(os.listdir(bd)):
        md = os.path.join(bd, model)
        if not os.path.isdir(md): continue
        for f in sorted(os.listdir(md)):
            if not f.lower().endswith('.plf'): continue
            p = os.path.join(md, f)
            d = open(p, 'rb').read()
            groups[(brand, len(d))].append((model, d))
            # strings >= 10 chars, printable ascii
            for m in re.finditer(rb'[ -~]{10,}', d):
                s = m.group().decode('ascii', 'ignore')
                strings_rows.append([brand, model, m.start(), s])

skeleton = []
print('%-8s %10s %4s %5s %s' % ('brand','size','n','buckets','skeleton buckets (agreement>=90%)'))
for (brand, sz), mem in sorted(groups.items()):
    if len(mem) < 3: continue
    n = min(len(d) for _, d in mem[:12])
    mem = mem[:12]
    ncols = n // B
    sk = []
    for bi in range(ncols):
        off = bi * B
        cols = [d[off:off+B] for _, d in mem]
        # count positions where all members agree
        agree = 0
        ref = cols[0]
        for pos in range(0, B, 16):
            chunk = ref[pos:pos+16]
            if all(c[pos:pos+16] == chunk for c in cols[1:]):
                agree += 16
        pct = agree / B * 100
        skeleton.append([brand, sz, len(mem), off, round(pct,1), 'SKELETON' if pct>=90 else ('MIXED' if pct>=40 else 'PARAM')])
        if pct >= 90: sk.append(off)
    # compress sk into ranges
    rng = []
    for o in sk:
        if rng and o == rng[-1][1] + B: rng[-1][1] = o
        else: rng.append([o, o])
    rs = ', '.join(f'{a//1024}K-{(b+B)//1024}K' for a,b in rng[:12])
    print('%-8s %10d %4d %5d  %s' % (brand, sz, len(mem), ncols, rs if rs else '(none)'))

with open(os.path.join(REPO,'data','skeleton_map.csv'),'w',newline='',encoding='utf-8-sig') as fh:
    w=csv.writer(fh); w.writerow(['brand','size_class','members','offset','agreement_pct','class'])
    w.writerows(skeleton)

with open(os.path.join(REPO,'data','strings_by_lens.csv'),'w',newline='',encoding='utf-8-sig') as fh:
    w=csv.writer(fh); w.writerow(['brand','model','offset','string'])
    w.writerows(strings_rows)

print('\nskeleton rows', len(skeleton), '| string rows', len(strings_rows))

# top strings overall
from collections import Counter
c = Counter(s[3] for s in strings_rows)
print('\nmost common strings across all files:')
for s, k in c.most_common(25):
    print(f'  {k:4d}x  {s[:70]}')
