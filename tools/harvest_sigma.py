"""Harvest every Sigma L-Mount lens .plf: list page -> detail page -> license inc -> .plf"""
import re, os, time, urllib.request, json

UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36'}
LIST = 'https://www.sigma-global.com/en/support/firmware/?category=lenses&mount=l-mount'
OUT = r'C:\Users\ni\Doubao\chats\2026-12-07\new-chat-10\lens_fw\sigma'
os.makedirs(OUT, exist_ok=True)

def get(url, raw=False):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=40) as r:
        b = r.read()
    return b if raw else b.decode('utf-8', 'ignore')

html = get(LIST)
slugs = sorted(set(re.findall(r'href="(/en/support/firmware/[^"?]+/?\?mount=l-mount)"', html)))
print(f'L-Mount product pages: {len(slugs)}')

rows = []
for s in slugs:
    url = 'https://www.sigma-global.com' + s
    try:
        page = get(url)
    except Exception as e:
        print(f'  PAGE FAIL {s}: {e}'); continue
    title = re.search(r'<h1[^>]*>(.*?)</h1>', page, re.S)
    name = re.sub(r'<[^>]+>', ' ', title.group(1)) if title else '?'
    name = ' '.join(name.split())
    ids = re.findall(r'data-modalelm-resource-id="(\d+)"', page)
    plf = None
    for rid in ids[:3]:
        try:
            inc = get(f'https://www.sigma-global.com/en/support/include/license_agreement/detail_{rid}.inc')
        except Exception:
            continue
        m = re.search(r'/en/support/download/([^"]+\.plf)', inc)
        if m:
            plf = m.group(1)
            break
    rows.append({'slug': s.split('/')[-2] if s.endswith('/') else s.split('/')[-1], 'name': name, 'plf': plf, 'url': url})
    print(f'  {name[:34]:34s} -> {plf}')
    time.sleep(0.6)

found = [r for r in rows if r['plf']]
print(f'\n.plf found: {len(found)} / {len(rows)}')

for r in found:
    dst = os.path.join(OUT, r['plf'])
    if os.path.exists(dst):
        continue
    try:
        b = get(f'https://www.sigma-global.com/en/support/download/{r["plf"]}', raw=True)
        open(dst, 'wb').write(b)
        print(f'  saved {r["plf"]} {len(b):,}')
    except Exception as e:
        print(f'  DL FAIL {r["plf"]}: {e}')
    time.sleep(0.6)

json.dump(rows, open(os.path.join(OUT, 'sigma_index.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('\nindex -> sigma_index.json')
