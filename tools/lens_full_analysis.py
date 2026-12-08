"""Full per-lens analysis: header dump, segment markers, task names, string samples,
entropy profile, compression fingerprint. Output CSV + optional markdown summary.
"""
import os, re, csv, math, json
from collections import Counter

REPO = r'C:\Users\ni\Doubao\chats\2026-12-07\new-chat-10\repo_lens_focus\lumix-focus-speed-research-on-full-frame-lens'
SOF = b'LENS-UPDATE-FILE-SOF:'
EOH = b'LENS-UPDATE-FILE-EOH:'

MAGIC = {
    bytes.fromhex('789c'): 'zlib',
    bytes.fromhex('7801'): 'zlib-low',
    bytes.fromhex('1f8b'): 'gzip',
    bytes.fromhex('fd377a58'): 'xz',
    bytes.fromhex('04224d18'): 'lz4-frame',
    bytes.fromhex('5d000000'): 'lzma',
    bytes.fromhex('28b52ffd'): 'zstd',
    bytes.fromhex('504b0304'): 'zip',
}

def entropy(b):
    if not b: return 0.0
    f = Counter(b); n = len(b)
    return -sum((c/n)*math.log2(c/n) for c in f.values())

def ent_profile(b, step=65536):
    return [round(entropy(b[i:i+step]), 2) for i in range(0, len(b), step)]

def find_magic(b, start):
    for m, name in MAGIC.items():
        p = b.find(m, start)
        if p >= 0:
            return f'{name}@{p}'
    return ''

def analyse(path, brand, model, fname):
    b = open(path, 'rb').read()
    r = {'brand': brand, 'model': model, 'file': fname, 'bytes': len(b)}
    r['sof'] = b[:21] == SOF
    r['header_hex'] = b[0x15:0x45].hex()
    if r['sof']:
        r['v16'] = b[0x16:0x18].hex()
        r['f18'] = int.from_bytes(b[0x18:0x1a], 'big')
        r['f1a'] = b[0x1a]
        r['f1c'] = b[0x1c]
        r['segments'] = int.from_bytes(b[0x1e:0x20], 'little')
        r['model_id'] = int.from_bytes(b[0x20:0x24], 'big')
        r['f24'] = int.from_bytes(b[0x24:0x26], 'big')
    r['eoh_off'] = b.find(EOH)
    r['data_start'] = (r['eoh_off'] + 21 + 12) if r['eoh_off'] > 0 else 0
    txt = b.decode('latin-1')
    # segment markers
    for key, m in [('m_PSLFDH','PSLFDH'),('m_HDFLSP','HDFLSP'),('m_PSLFDI','PSLFDI'),
                   ('m_IDFLSP','IDFLSP'),('m_PSLF00','PSLF00'),('m_EOPSLF','EOPSLF'),('m_empty','@@@@')]:
        r[key] = txt.count(m)
    # task / kernel object names
    names = sorted(set(re.findall(r'\b[A-Z][A-Z0-9_]{2,}_TSK\b', txt)))
    r['tsk_names'] = '|'.join(names)
    r['tsk_count'] = len(names)
    for k in ('SEM', 'DTQ', 'FLG', 'CYC'):
        nm = sorted(set(re.findall(r'\b[A-Z][A-Z0-9_]{2,}_' + k + r'\b', txt)))
        r[k.lower() + '_names'] = '|'.join(nm)
    # strings
    strs = [s for s in re.findall(r'[ -~]{8,}', txt)][:40]
    r['str_sample'] = ' | '.join(strs)[:600]
    r['name_string'] = (re.search(r'LUMIX S [0-9/\-. ]{3,32}', txt) or [None])[0] if re.search(r'LUMIX S [0-9/\-. ]{3,32}', txt) else ''
    m = re.search(r'LUMIX S [0-9/\-. ]{3,32}', txt)
    r['name_string'] = m.group(0).strip() if m else ''
    # code fingerprints
    r['bx_lr'] = b.count(b'\x70\x47')
    r['ret64'] = b.count(b'\xc0\x03\x5f\xd6')
    r['hi_ent'] = sum(1 for i in range(0, len(b)-4096, 4096) if entropy(b[i:i+4096]) >= 7.0)
    r['ent_mean'] = round(entropy(b), 2)
    r['ent_head'] = round(entropy(b[:65536]), 2)
    r['magic_in_file'] = find_magic(b, 0)
    r['magic_after_data'] = find_magic(b, r['data_start']) if r['data_start'] else ''
    # 0x4770 density over data区
    tail = b[r['data_start']:] if r['data_start'] else b
    r['bx_lr_tail'] = tail.count(b'\x70\x47')
    return r

def main():
    rows = []
    fw = os.path.join(REPO, 'firmware')
    for brand in sorted(os.listdir(fw)):
        bd = os.path.join(fw, brand)
        if not os.path.isdir(bd): continue
        for model in sorted(os.listdir(bd)):
            md = os.path.join(bd, model)
            if not os.path.isdir(md): continue
            for f in sorted(os.listdir(md)):
                if f.lower().endswith('.plf'):
                    rows.append(analyse(os.path.join(md, f), brand, model, f))
    keys = ['brand','model','file','bytes','sof','v16','f18','f1a','f1c','segments','model_id','f24',
            'eoh_off','data_start','header_hex','tsk_count','tsk_names','sem_names','dtq_names',
            'flg_names','cyc_names','m_PSLFDH','m_HDFLSP','m_PSLFDI','m_IDFLSP','m_PSLF00','m_EOPSLF','m_empty',
            'bx_lr','ret64','bx_lr_tail','hi_ent','ent_mean','ent_head','magic_in_file','magic_after_data',
            'name_string','str_sample']
    for r in rows:
        for k in keys:
            r.setdefault(k, '')
    out = os.path.join(REPO, 'data', 'lens_full_analysis.csv')
    with open(out, 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader(); w.writerows(rows)
    print(f'{len(rows)} rows -> {out}')

    # quick stats
    print('\nsegments:', Counter(r.get('segments') for r in rows))
    print('v16:', Counter(r.get('v16') for r in rows))
    print('tsk_count>0:', sum(1 for r in rows if r['tsk_count'] and int(r['tsk_count']) > 0))
    print('magic hits:', Counter(r['magic_after_data'] for r in rows if r['magic_after_data']))

if __name__ == '__main__':
    main()
