"""Scan all .plf for known compression/archive container magics, anywhere in file."""
import os, csv
from collections import Counter, defaultdict

REPO = r'C:\Users\ni\Doubao\chats\2026-12-07\new-chat-10\repo_lens_focus\lumix-focus-speed-research-on-full-frame-lens'
FW = os.path.join(REPO, 'firmware')

MAGICS = {
    'gzip':        b'\x1f\x8b\x08',
    'zlib-78-01':  b'\x78\x01',
    'zlib-78-9c':  b'\x78\x9c',
    'zlib-78-da':  b'\x78\xda',
    'lz4-frame':   b'\x04\x22\x4d\x18',
    'lz4-legacy':  b'\x02\x21\x4c\x18',
    'zstd':        b'\x28\xb5\x2f\xfd',
    'xz':          b'\xfd\x37\x7a\x58\x5a\x00',
    'lzma-alone':  b'\x5d\x00\x00',
    '7z':          b'\x37\x7a\xbc\xaf\x27\x1c',
    'bzip2':       b'\x42\x5a\x68',
    'rar':         b'\x52\x61\x72\x21\x1a\x07',
    'pkzip':       b'\x50\x4b\x03\x04',
    'lzo':         b'\x89\x4c\x5a\x4f',
    'snappy-frame':b'\xff\x06\x00\x00sNaPpY',
    'aes-sbox-start': b'\x63\x7c\x77\x7b\xf2\x6b\x6f\xc5',  # AES S-box 常量表
}

hits = defaultdict(list)   # (brand, magic) -> [ (file, first_offsets...) ]
totals = Counter()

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
            n = len(data)
            for name, m in MAGICS.items():
                cnt = 0
                offs = []
                start = 0
                while True:
                    i = data.find(m, start)
                    if i < 0: break
                    cnt += 1
                    if len(offs) < 5: offs.append(i)
                    start = i + 1
                    if cnt > 100000: break
                if cnt:
                    hits[(brand, name)].append((f, n, cnt, offs))
                    totals[(brand, name)] += cnt

print('%-10s %-14s %6s %10s  %s' % ('brand','magic','files','occurrences','sample offsets'))
for (brand, name), lst in sorted(hits.items()):
    print('%-10s %-14s %6d %10d  %s' % (brand, name, len(lst), totals[(brand,name)],
          ','.join(str(o) for o in lst[0][3][:4])))

with open(os.path.join(REPO,'data','magic_scan.csv'),'w',newline='',encoding='utf-8-sig') as fh:
    w = csv.writer(fh); w.writerow(['brand','magic','file','file_size','occurrences','sample_offsets'])
    for (brand,name), lst in sorted(hits.items()):
        for f,n,c,offs in lst:
            w.writerow([brand,name,f,n,c,'|'.join(map(str,offs))])
print('\nno-hit brands:', [b for b in sorted(set(k[0] for k in hits))])
