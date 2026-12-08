"""Try zlib decompression on the compressed lens firmware blocks."""
import os, re, zlib, csv

REPO = r'C:\Users\ni\Doubao\chats\2026-12-07\new-chat-10\repo_lens_focus\lumix-focus-speed-research-on-full-frame-lens'
FW = os.path.join(REPO, 'firmware')
MAGICS = [bytes.fromhex('789c'), bytes.fromhex('7801'), bytes.fromhex('78da')]

def find_zlib(b, start=0x400):
    for m in MAGICS:
        p = b.find(m, start)
        if p >= 0:
            return p
    return -1

def try_decompress(b, p):
    for wbits in (15, -15, 31, 47):
        try:
            d = zlib.decompressobj(wbits)
            out = d.decompress(b[p:]) + d.flush()
            if len(out) > 1024:
                return len(out), out, wbits
        except Exception:
            continue
    return 0, b'', 0

rows = []
for brand in sorted(os.listdir(FW)):
    bd = os.path.join(FW, brand)
    if not os.path.isdir(bd): continue
    for model in sorted(os.listdir(bd)):
        md = os.path.join(bd, model)
        if not os.path.isdir(md): continue
        for f in sorted(os.listdir(md)):
            if not f.lower().endswith('.plf'): continue
            p = os.path.join(md, f)
            b = open(p, 'rb').read()
            z = find_zlib(b)
            res = {'brand': brand, 'model': model, 'file': f, 'bytes': len(b), 'zlib_at': z}
            if z > 0:
                n, out, wb = try_decompress(b, z)
                res['decomp_bytes'] = n
                res['wbits'] = wb
                if n:
                    res['ratio'] = round(n / max(1, len(b) - z), 2)
                    res['bx_lr_dec'] = out.count(b'\x70\x47')
                    res['ret64_dec'] = out.count(b'\xc0\x03\x5f\xd6')
                    t = out.decode('latin-1')
                    nm = sorted(set(re.findall(r'\b[A-Z][A-Z0-9_]{2,}_TSK\b', t)))
                    res['tsk_dec'] = '|'.join(nm)
                    res['strs_dec'] = ' | '.join(re.findall(r'[ -~]{10,}', t)[:12])[:300]
                    dd = os.path.join(os.path.dirname(p), f.replace('.plf', '.plf.dec'))
                    open(dd, 'wb').write(out)
            rows.append(res)

keys = ['brand','model','file','bytes','zlib_at','decomp_bytes','wbits','ratio','bx_lr_dec','ret64_dec','tsk_dec','strs_dec']
for r in rows:
    for k in keys: r.setdefault(k, '')
out = os.path.join(REPO, 'data', 'decompress_report.csv')
with open(out, 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(rows)
ok = [r for r in rows if r.get('decomp_bytes')]
print(f'files={len(rows)}  with zlib={sum(1 for r in rows if r["zlib_at"]>0)}  decompressed OK={len(ok)}')
for r in ok[:20]:
    print(f"  {r['file']:16s} {r['bytes']:>9} -> {r['decomp_bytes']:>9}  wb={r['wbits']} ratio={r['ratio']} tsk={len(str(r['tsk_dec']).split('|')) if r['tsk_dec'] else 0}")
