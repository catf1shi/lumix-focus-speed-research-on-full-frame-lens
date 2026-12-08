"""Build a per-lens capability matrix from the archived .plf files.
Output: data/lens_capability.csv

Each row = one lens model (shared firmware is still listed per model).
Columns are firmware-derived facts only, no model-specific body assumptions.
"""
import os, re, csv, math

REPO = r'C:\Users\ni\Doubao\chats\2026-12-07\new-chat-10\repo_lens_focus\lumix-focus-speed-research-on-full-frame-lens'
SOF = b'LENS-UPDATE-FILE-SOF:'

KEYS = {
    'dfd': [b'EXP1_TSK', b'EXP2_TSK'],
    'ois': [b'OIS_TSK', b'OIS_DTQ', b'OIS_FLG', b'OIS_CYC', b'OIS'],
    'bluetooth': [b'BLCOM_TSK', b'BLCOM_DTQ', b'BLCOM'],
    'uart': [b'UART_FLG'],
    'spi': [b'SPI_SUBFI_FLG'],
    'sem': [b'SEM_MS_SUBFI', b'SEM_MS_SUBO'],
    'segm': [b'PSLFDH', b'HDFLSP', b'PSLFDI', b'EOPSLF'],
    'name_pana': [b'LUMIX S '],
    'name_leica': [b'SUMMICRON', b'SUMMILUX', b'ELMARIT', b'ELMAR'],
    'name_sigma': [b'SIGMA'],
}

def ent(b):
    if not b: return 0.0
    f = {}
    for x in b:
        f[x] = f.get(x, 0) + 1
    n = len(b)
    return -sum((c/n)*math.log2(c/n) for c in f.values())

def hi_blocks(b, bs=4096, thr=7.0):
    return sum(1 for i in range(0, len(b)-bs, bs) if ent(b[i:i+bs]) >= thr)

def scan(path, brand, model, fname):
    b = open(path, 'rb').read()
    r = {'brand': brand, 'model': model, 'file': fname, 'bytes': len(b)}
    if b[:21] == SOF:
        r['vendor_16'] = b[0x16:0x18].hex()
        r['f18'] = int.from_bytes(b[0x18:0x1a], 'big')
        r['segments'] = int.from_bytes(b[0x1e:0x20], 'little')
        r['model_id'] = int.from_bytes(b[0x20:0x24], 'big')
    r['eoh_off'] = b.find(b'LENS-UPDATE-FILE-EOH:')
    for k, pats in KEYS.items():
        r[k] = sum(b.count(p) for p in pats)
    r['tsk'] = len(re.findall(rb'\b[A-Z0-9_]{3,}_TSK\b', b))
    r['dtq'] = len(re.findall(rb'\b[A-Z0-9_]{3,}_DTQ\b', b))
    r['bx_lr'] = b.count(b'\x70\x47')
    r['arm64_ret'] = b.count(b'\xc0\x03\x5f\xd6')
    r['hi_ent'] = hi_blocks(b)
    txt = b.decode('latin-1')
    m = re.search(r'LUMIX S [0-9/\-. ]{3,32}', txt)
    r['name_string'] = m.group(0).strip() if m else ''
    return r

def main():
    rows = []
    fw = os.path.join(REPO, 'firmware')
    for brand in sorted(os.listdir(fw)):
        bd = os.path.join(fw, brand)
        if not os.path.isdir(bd):
            continue
        for model in sorted(os.listdir(bd)):
            md = os.path.join(bd, model)
            if not os.path.isdir(md):
                continue
            for f in sorted(os.listdir(md)):
                if f.lower().endswith('.plf'):
                    rows.append(scan(os.path.join(md, f), brand, model, f))
    out = os.path.join(REPO, 'data', 'lens_capability.csv')
    keys = ['brand','model','file','bytes','vendor_16','f18','segments','model_id','eoh_off',
            'dfd','ois','bluetooth','uart','spi','sem','segm','tsk','dtq','bx_lr','arm64_ret',
            'hi_ent','name_pana','name_leica','name_sigma','name_string']
    for r in rows:
        for k in keys:
            r.setdefault(k, '')
    with open(out, 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader(); w.writerows(rows)
    print(f'{len(rows)} lens rows -> {out}')

    from collections import Counter, defaultdict
    print('\n[by brand] rows | dfd>0 | ois>0 | bt>0 | segm>0 | tsk>0')
    agg = defaultdict(lambda: [0]*6)
    for r in rows:
        a = agg[r['brand']]
        a[0] += 1
        a[1] += 1 if (isinstance(r['dfd'], int) and r['dfd'] > 0) else 0
        a[2] += 1 if (isinstance(r['ois'], int) and r['ois'] > 2) else 0
        a[3] += 1 if (isinstance(r['bluetooth'], int) and r['bluetooth'] > 0) else 0
        a[4] += 1 if (isinstance(r['segm'], int) and r['segm'] > 0) else 0
        a[5] += 1 if (isinstance(r['tsk'], int) and r['tsk'] > 0) else 0
    for k, v in agg.items():
        print(f'  {k:10s} {v[0]:3d} | {v[1]:3d} | {v[2]:3d} | {v[3]:3d} | {v[4]:3d} | {v[5]:3d}')
    print('\n[plain vs compressed] bx_lr>=100:', sum(1 for r in rows if r['bx_lr'] >= 100),
          ' / <=10:', sum(1 for r in rows if r['bx_lr'] <= 10))

if __name__ == '__main__':
    main()
