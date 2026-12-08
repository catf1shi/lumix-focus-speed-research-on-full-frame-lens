"""Try LZMA/XZ decompression at every '5d 00 00' / xz magic offset in all plf."""
import os, lzma, zlib, csv
from collections import defaultdict

REPO = r'C:\Users\ni\Doubao\chats\2026-12-07\new-chat-10\repo_lens_focus\lumix-focus-speed-research-on-full-frame-lens'
FW = os.path.join(REPO, 'firmware')

CAND = [b'\x5d\x00\x00', b'\xfd\x37\x7a\x58\x5a\x00']
rows = []
ok_total = 0

for brand in sorted(os.listdir(FW)):
    bd = os.path.join(FW, brand)
    if not os.path.isdir(bd): continue
    for model in sorted(os.listdir(bd)):
        md = os.path.join(bd, model)
        if not os.path.isdir(md): continue
        for f in sorted(os.listdir(md)):
            if not f.lower().endswith('.plf'): continue
            p = os.path.join(md, f)
            data = open(p, 'rb').read()
            tried = succ = 0
            best = None
            for magic in CAND:
                start = 0
                while True:
                    i = data.find(magic, start)
                    if i < 0: break
                    start = i + 1
                    tried += 1
                    for fmt in (lzma.FORMAT_ALONE, lzma.FORMAT_XZ, lzma.FORMAT_AUTO):
                        try:
                            out = lzma.decompress(data[i:], format=fmt)
                            if len(out) > 4096:
                                succ += 1
                                if best is None: best = (i, fmt, len(out))
                            break
                        except Exception:
                            continue
            if tried:
                rows.append([brand, f, len(data), tried, succ, best[0] if best else '',
                             best[2] if best else ''])
                ok_total += succ

print('%s %-28s %10s %6s %6s %s' % ('brand','file','size','tried','ok','first_ok(offset,len)'))
for r in rows:
    if r[5]: print('%s %-28s %10d %6d %6d  @%s -> %s bytes' % (r[0],r[1],r[2],r[3],r[4],r[5],r[6]))
print('\ntotal successful streams:', ok_total, '| offsets tried:', sum(r[3] for r in rows))

with open(os.path.join(REPO,'data','lzma_test.csv'),'w',newline='',encoding='utf-8-sig') as fh:
    w=csv.writer(fh); w.writerow(['brand','file','size','offsets_tried','successes','first_ok_offset','first_ok_len'])
    w.writerows(rows)
