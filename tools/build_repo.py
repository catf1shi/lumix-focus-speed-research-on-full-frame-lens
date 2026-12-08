"""Build the repo tree: firmware/<brand>/<model>/... plus data inventory."""
import os, re, json, shutil, zipfile

BASE = r'C:\Users\ni\Doubao\chats\2026-12-07\new-chat-10'
REPO = os.path.join(BASE, 'repo_lens_focus', 'lumix-focus-speed-research-on-full-frame-lens')
PAN_ZIP = os.path.join(BASE, 'lens_fw', 'all')
SIG_PLF = os.path.join(BASE, 'lens_fw', 'sigma')

def slug(name):
    n = name.replace('(L-Mount)', '').replace('(l-mount)', '')
    n = n.replace('|', ' ')
    n = re.sub(r'[^0-9A-Za-z\u4e00-\u9fff]+', '_', n)
    return re.sub(r'_+', '_', n).strip('_')

for d in ('firmware/panasonic', 'firmware/sigma', 'firmware/leica',
          'firmware/samyang', 'firmware/viltrox', 'notes', 'tools', 'data'):
    os.makedirs(os.path.join(REPO, d), exist_ok=True)

# ---- Panasonic: zip + unpacked plf per model ----
pan_count = 0
for z in sorted(os.listdir(PAN_ZIP)):
    if not z.lower().endswith('.zip'):
        continue
    model = z.split('V')[0]          # S-R2060
    dst = os.path.join(REPO, 'firmware', 'panasonic', model)
    os.makedirs(dst, exist_ok=True)
    shutil.copy2(os.path.join(PAN_ZIP, z), os.path.join(dst, z))
    try:
        with zipfile.ZipFile(os.path.join(PAN_ZIP, z)) as zf:
            for n in zf.namelist():
                if n.lower().endswith('.plf'):
                    data = zf.read(n)
                    open(os.path.join(dst, os.path.basename(n)), 'wb').write(data)
    except Exception as e:
        print('unzip fail', z, e)
    pan_count += 1
print('panasonic models:', pan_count)

# ---- Sigma: plf per model ----
idx = json.load(open(os.path.join(SIG_PLF, 'sigma_index.json'), encoding='utf-8'))
sig_rows, sig_models = [], set()
for r in idx:
    if not r.get('plf'):
        continue
    name = slug(r['name'])
    if name in sig_models:
        continue
    src = os.path.join(SIG_PLF, r['plf'])
    if not os.path.exists(src):
        print('missing', r['plf']); continue
    dst = os.path.join(REPO, 'firmware', 'sigma', name)
    os.makedirs(dst, exist_ok=True)
    shutil.copy2(src, os.path.join(dst, r['plf']))
    sig_models.add(name)
    sig_rows.append((name, r['plf'], os.path.getsize(src)))
print('sigma models:', len(sig_models))

# ---- placeholder READMEs ----
for brand, txt in [
 ('leica', 'LEICA\n\n入口：https://leica-camera.com/en-int/downloads （Drupal AJAX，未取到静态直链）\n推测格式 `.lfu`（Leica Firmware Update）。\n状态：待补。\n'),
 ('samyang', 'SAMYANG\n\nL 卡口新镜头改为「机身内更新」（固件放 SD 卡根目录由相机菜单执行），\n示例 AF 35-150mm F2-2.8 L Version3.6。旧路线为 .hex + Lens Manager。\n状态：待补。\n'),
 ('viltrox', 'VILTROX\n\n扩展名 `.vtx` / `.bin`；更新方式为拖入 USB 盘 "Viltrox DFU"。\n入口：https://viltrox.com/pages/download-center-1\n状态：待补。\n')]:
    open(os.path.join(REPO, 'firmware', brand, 'README.md'), 'w', encoding='utf-8').write(txt)

size = 0
for root, _, files in os.walk(os.path.join(REPO, 'firmware')):
    size += sum(os.path.getsize(os.path.join(root, f)) for f in files)
print(f'firmware total: {size/1048576:.1f} MB')
