"""Generic .plf (LENS-UPDATE-FILE) container probe.
Works for both Panasonic (3 segments, EOH @0x58) and Sigma (2 segments, EOH @0x45).
Emits one CSV row per file.
"""
import os, re, sys, csv, math, struct, json

SOF = b'LENS-UPDATE-FILE-SOF:'
EOH = b'LENS-UPDATE-FILE-EOH:'

def entropy(b):
    if not b: return 0.0
    f = {}
    for x in b:
        f[x] = f.get(x, 0) + 1
    n = len(b)
    return -sum((c / n) * math.log2(c / n) for c in f.values())

def hi_blocks(b, bs=4096, thr=7.0):
    n = 0
    for i in range(0, len(b) - bs, bs):
        if entropy(b[i:i + bs]) >= thr:
            n += 1
    return n

def probe(path):
    b = open(path, 'rb').read()
    r = {'file': os.path.basename(path), 'size': len(b)}
    r['sof_ok'] = b[:21] == SOF
    r['eoh_off'] = b.find(EOH)
    if r['sof_ok']:
        r['f16'] = b[0x16:0x18].hex()
        r['f18'] = int.from_bytes(b[0x18:0x1a], 'big')
        r['f1a'] = b[0x1a]
        r['nseg'] = int.from_bytes(b[0x1e:0x20], 'little')
        r['model_id'] = int.from_bytes(b[0x20:0x24], 'big')
    txt = b.decode('latin-1')
    # RTOS object names
    for tag in ('TSK', 'SEM', 'DTQ', 'FLG', 'CYC'):
        r[tag] = len(re.findall(r'\b[A-Z0-9_]{3,}[A-Z0-9_]*_' + tag + r'\b', txt))
    r['hi_ent'] = hi_blocks(b)
    # segment markers
    r['PSLFDH'] = txt.count('PSLFDH')
    r['HDFLSP'] = txt.count('HDFLSP')
    r['PSLFDI'] = txt.count('PSLFDI')
    r['EOPSLF'] = txt.count('EOPSLF')
    # identity strings
    m = re.search(r'LUMIX S [0-9/\-. ]{3,32}', txt)
    r['lumix_name'] = m.group(0).strip() if m else ''
    m2 = re.search(r'SIGMA[ ]{0,2}[0-9/\-. F]{0,40}', txt)
    r['sig_str'] = (m2.group(0).strip()[:44]) if m2 else ''
    # code fingerprints: thumb bx lr (0x4770) vs arm64 ret
    r['bx_lr'] = b.count(b'\x70\x47')
    r['arm64_ret'] = b.count(b'\xc0\x03\x5f\xd6')
    return r

def main(dirs, out_csv):
    rows = []
    for d in dirs:
        for root, _, files in os.walk(d):
            for f in files:
                if f.lower().endswith('.plf'):
                    p = os.path.join(root, f)
                    try:
                        rows.append(probe(p))
                    except Exception as e:
                        print(f'FAIL {p}: {e}')
    if rows:
        keys = list(rows[0].keys())
        with open(out_csv, 'w', newline='', encoding='utf-8-sig') as fh:
            w = csv.DictWriter(fh, fieldnames=keys)
            w.writeheader()
            w.writerows(rows)
    print(f'{len(rows)} files -> {out_csv}')
    # summary
    from collections import Counter
    print('nseg dist:', Counter(r.get('nseg') for r in rows))
    print('eoh_off dist:', Counter(r.get('eoh_off') for r in rows))
    print('f16 dist:', Counter(r.get('f16') for r in rows))
    print('f18 dist:', Counter(r.get('f18') for r in rows))
    print('model_id dist:', Counter(r.get('model_id') for r in rows))
    print('TSK>0:', sum(1 for r in rows if r.get('TSK', 0) > 0))

if __name__ == '__main__':
    main(sys.argv[1:-1], sys.argv[-1])
