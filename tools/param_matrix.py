"""Group panasonic symbols into parameter families and build a per-lens matrix."""
import csv, os, re
from collections import defaultdict

REPO = r'C:\Users\ni\Doubao\chats\2026-12-07\new-chat-10\repo_lens_focus\lumix-focus-speed-research-on-full-frame-lens'

GROUPS = {
    'POSITION':  r'FocPos|ZmPos|IrsMR|IrsApNo|PhChkPos|PosA|SinkZure',
    'DRIVE':     r'Pls|Vel|Step|Stroke|Drv|Feq|PulseNum|RpDivNum|Outwd',
    'FILTER_GAIN': r'Gain|Phs|Shft|Shift|Slope|Hys|_AD|GyroDC|RefAdj',
    'OIS':       r'OIS|Gyro|GyYaw|GyPit|Yaw|Pit',
    'COMM_LINK': r'TSK|DTQ|FLG|SEM|SPI|LensData|RefM|DataRef|Latch',
    'PARAM_TABLE': r'tun|_tbl|Adrs|AdjData|BaseData|ResultName|DevelopStep|Imode',
    'TRACKING':  r'Trk|Tracking|Atn|Object',
    'ERROR':     r'Err|Error',
}

rows = list(csv.DictReader(open(os.path.join(REPO, 'data', 'symbols_strict.csv'), encoding='utf-8-sig')))
pan = [r for r in rows if r['brand'] == 'panasonic']
models = sorted({m for r in pan for m in r['models'].split('|') if m})

mat = defaultdict(lambda: defaultdict(int))
detail = defaultdict(list)
for r in pan:
    s = r['symbol']
    for g, pat in GROUPS.items():
        if re.search(pat, s):
            for m in r['models'].split('|'):
                if m:
                    mat[m][g] += 1
                    detail[(m, g)].append(s)

print('%-10s ' % 'model' + ''.join('%-11s' % g[:9] for g in GROUPS))
for m in models:
    print('%-10s ' % m + ''.join('%-11d' % mat[m][g] for g in GROUPS))

with open(os.path.join(REPO, 'data', 'panasonic_param_matrix.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.writer(fh); w.writerow(['model'] + list(GROUPS))
    for m in models:
        w.writerow([m] + [mat[m][g] for g in GROUPS])

# which lenses carry OIS symbols / which carry TSK table
for g in ('OIS', 'COMM_LINK', 'TRACKING', 'PARAM_TABLE'):
    have = [m for m in models if mat[m][g] > 0]
    print(f'\n{g}: {len(have)}/{len(models)} -> {", ".join(have)}')
    if have:
        print('   sample:', ', '.join(detail[(have[0], g)][:8]))

# key parameter symbols and their lens coverage
KEY = ['FocPos12FocPos26FHP', 'FocPosDiv12to26', 'ZmPos256ZmPos511FocLDP', 'IrsMRPosIrsApNo',
       'PulseNumPulseThr', 'RpDivNumstroke', 'ItunOIS_Gain_tbl', 'JtunOIS_Angle_tbl',
       'tunLAF_Area_tbl', 'WtucAllAdjAdrs_tbl', 'LensDataRefM', 'PtucLD_LensDataRefM',
       'CtunTrk2Obj_tbl', 'AtnTracking', 'TrkDistance', 'PixPitchMovMode', 'LifePtrnModec']
print('\n=== key symbols coverage ===')
for k in KEY:
    rr = [r for r in pan if r['symbol'] == k]
    if rr:
        print(f'  {k:28s} n={rr[0]["n_models"]:>2}  {rr[0]["models"][:70]}')
    else:
        print(f'  {k:28s} (not found as standalone)')
