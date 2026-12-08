"""Segment-level anatomy for all .plf: entropy + ARM code density profiling,
auto segmentation, per-segment kind classification.
Outputs:
  data/segment_profile.csv   (per file x per 8KB window)
  data/segment_map.csv       (per file x per detected segment)
"""
import os, re, math, csv, json
from collections import Counter

REPO = r'C:\Users\ni\Doubao\chats\2026-12-07\new-chat-10\repo_lens_focus\lumix-focus-speed-research-on-full-frame-lens'
FW = os.path.join(REPO, 'firmware')
SOF = b'LENS-UPDATE-FILE-SOF:'
EOH = b'LENS-UPDATE-FILE-EOH:'
WIN = 8192
BXLR = b'\x70\x47'          # thumb bx lr
RET64 = b'\xc0\x03\x5f\xd6' # arm64 ret

def entropy(b):
    if not b: return 0.0
    f = Counter(b); n = len(b)
    return -sum((c/n)*math.log2(c/n) for c in f.values())

def stats(b):
    e = entropy(b)
    n = len(b)
    code = (b.count(BXLR) + b.count(RET64)) / (n / 1024.0) if n else 0
    strs = len(re.findall(rb'[ -~]{8,}', b))
    return round(e, 2), round(code, 2), strs

def classify(e, code, strs, n):
    if n < 64: return 'TINY'
    if e >= 7.2 and code < 1.0: return 'ENC'
    if code >= 3.0: return 'CODE'
    if e >= 6.6 and strs < 8: return 'DATA-HI'
    if strs >= 8: return 'RES+STR'
    return 'DATA'

files = []
for brand in sorted(os.listdir(FW)):
    bd = os.path.join(FW, brand)
    if not os.path.isdir(bd): continue
    for model in sorted(os.listdir(bd)):
        md = os.path.join(bd, model)
        if not os.path.isdir(md): continue
        for f in sorted(os.listdir(md)):
            if f.lower().endswith('.plf'):
                files.append((brand, model, os.path.join(md, f), f))

prof_rows, seg_rows = [], []
for brand, model, p, f in files:
    b = open(p, 'rb').read()
    total = len(b)
    eoh = b.find(EOH)
    dstart = eoh + 21 + 12 if eoh > 0 else 0
    wins = []
    for off in range(0, total, WIN):
        chunk = b[off:off+WIN]
        e, c, s = stats(chunk)
        wins.append({'off': off, 'e': e, 'c': c, 's': s})
        prof_rows.append([brand, model, f, off, len(chunk), e, c, s])
    # auto segmentation
    segs, cur = [], None
    for w in wins:
        kind = classify(w['e'], w['c'], w['s'], WIN)
        if cur is None:
            cur = {'start': w['off'], 'end': w['off'] + WIN, 'kinds': [kind],
                   'ec': [w['e']], 'cc': [w['c']]}
        elif cur['kinds'][-1] == kind:
            cur['end'] = w['off'] + WIN; cur['ec'].append(w['e']); cur['cc'].append(w['c'])
        else:
            segs.append(cur)
            cur = {'start': w['off'], 'end': w['off'] + WIN, 'kinds': [kind],
                   'ec': [w['e']], 'cc': [w['c']]}
    if cur: segs.append(cur)
    # merge tiny segments into previous
    merged = []
    for s in segs:
        if merged and (s['end'] - s['start']) < WIN * 2 and len(s['kinds']) < 2:
            merged[-1]['end'] = s['end']; merged[-1]['kinds'].append(s['kinds'][0])
            merged[-1]['ec'] += s['ec']; merged[-1]['cc'] += s['cc']
        else:
            merged.append(s)
    for i, s in enumerate(merged):
        n = s['end'] - s['start']
        kind = Counter(s['kinds']).most_common(1)[0][0]
        chunk = b[s['start']:s['end']]
        e, c, st = stats(chunk)
        seg_rows.append([brand, model, f, i, s['start'], s['end'], n,
                         round(n/total*100, 1), kind, e, c, st])

os.makedirs(os.path.join(REPO, 'data'), exist_ok=True)
with open(os.path.join(REPO, 'data', 'segment_profile.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.writer(fh); w.writerow(['brand','model','file','offset','size','entropy','code_density','str_count'])
    w.writerows(prof_rows)

with open(os.path.join(REPO, 'data', 'segment_map.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.writer(fh); w.writerow(['brand','model','file','seg_idx','start','end','size','pct','kind','entropy','code_density','str_count'])
    w.writerows(seg_rows)

print('files', len(files), 'profile rows', len(prof_rows), 'segments', len(seg_rows))
print('\nkind distribution by brand:')
agg = {}
for r in seg_rows:
    agg.setdefault(r[0], Counter())[r[8]] += 1
for k, v in agg.items():
    print(' ', k, dict(v))
