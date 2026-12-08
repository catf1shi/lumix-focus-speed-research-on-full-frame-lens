"""Locate tuning-table symbols in flash and find their address references.

Strategy: find the symbol string offset, then search all 4-byte-aligned words for
value == str_off + base for candidate load bases. A hit means a literal pool holds
the (absolute or offset-form) address -> the referencing code is nearby.
"""
import os, re, struct, csv, sys
from collections import defaultdict

REPO = r'C:\Users\ni\Doubao\chats\2026-12-07\new-chat-10\repo_lens_focus\lumix-focus-speed-research-on-full-frame-lens'
FW = os.path.join(REPO, 'firmware', 'panasonic')

TARGETS = ['tunLAF_Area_tbl', 'CtunTrk2Obj_tbl', 'ItunOIS_Gain_tbl', 'JtunOIS_Angle_tbl',
           'WtucAllAdjAdrs_tbl', 'GtunImode2Step_tbl', 'HtucApvel2Imode_tbl', 'AllAdjAdrsData',
           'LensDataRefM', 'FocPosDiv12to26', 'FocPos12FocPos26FHP']
BASES = [0x0, 0x08000000, 0x04000000, 0x10000000, 0x00040000, 0x01000000, 0x20000000]

rows = []
for model in sorted(os.listdir(FW)):
    md = os.path.join(FW, model)
    if not os.path.isdir(md): continue
    plf = [f for f in os.listdir(md) if f.lower().endswith('.plf')]
    if not plf: continue
    data = open(os.path.join(md, plf[0]), 'rb').read()

    # build word map (only for reasonable size)
    words = {}
    for off in range(0, len(data) - 4, 4):
        words.setdefault(struct.unpack_from('<I', data, off)[0], []).append(off)

    for sym in TARGETS:
        b = sym.encode() + b'\x00'
        idx = data.find(b)
        if idx < 0: continue
        hits = []
        for base in BASES:
            v = (idx + base) & 0xFFFFFFFF
            if v in words:
                for woff in words[v]:
                    hits.append((base, woff))
        # also try storing only low 16 bits match is skipped (too noisy)
        rows.append([model, sym, idx, len(hits),
                     ';'.join(f'base=0x{b:X}@0x{w:X}' for b, w in hits[:6])])
        print(f'{model:10s} {sym:24s} str@0x{idx:06X}  refs={len(hits)}  '
              + ';'.join(f'0x{w:06X}<-base0x{b:X}' for b, w in hits[:3]))

with open(os.path.join(REPO, 'data', 'symbol_refs.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.writer(fh); w.writerow(['model', 'symbol', 'str_offset', 'n_refs', 'refs'])
    w.writerows(rows)
print('\nrows', len(rows))
