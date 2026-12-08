#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""五家 literal pool 常量对比（Thumb）。"""
import os, csv, struct, collections
from capstone import *
from capstone.arm import ARM_REG_PC

REPO = r"C:\Users\ni\Doubao\chats\2026-12-07\new-chat-10\repo_lens_focus\lumix-focus-speed-research-on-full-frame-lens"
FW = os.path.join(REPO, "firmware")
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
md.detail = True

def targets(brand):
    out = []
    for r, _, fs in os.walk(os.path.join(FW, brand)):
        for f in fs:
            if f.lower().endswith(".plf"):
                out.append(os.path.join(r, f))
    return out

def extract(blob, cap=1 << 21):
    data = blob[:cap]
    pos, ln, start, runs = 0, 0, None, []
    ins_all = []
    while pos < len(data) - 1:
        ok = False
        for ins in md.disasm(data[pos:pos + 64], pos):
            ins_all.append(ins); pos += ins.size; ln += ins.size; ok = True
            if start is None: start = pos
        if not ok:
            if ln >= 128 and start is not None: runs.append((start, pos))
            start, ln = None, 0
            pos += 2
    if ln >= 128 and start is not None: runs.append((start, pos))
    floats = collections.Counter()
    big = []
    for (s0, e0) in sorted(runs, key=lambda r: r[1] - r[0], reverse=True)[:3]:
        if e0 - s0 < 2048: continue
        for ins in ins_all:
            if ins.address < s0 or ins.address >= e0: continue
            if ins.mnemonic not in ("ldr", "ldr.w") or len(ins.operands) < 2: continue
            mem = ins.operands[1].mem
            if not mem or mem.base != ARM_REG_PC: continue
            t = ins.address + 4 + mem.disp
            if t + 4 > len(data): continue
            fv = struct.unpack("<f", data[t:t + 4])[0]
            if 1e-4 <= abs(fv) <= 1e5 and (abs(fv) < 1e-3 or abs(fv) > 1e3):
                floats[round(fv, 6)] += 1
    return floats, sum(e0 - s0 for s0, e0 in sorted(runs, key=lambda r: r[1] - r[0], reverse=True)[:3] if e0 - s0 >= 2048)

rows = []
summary = []
for brand in ("leica", "samyang", "viltrox", "sigma"):
    fl = targets(brand)
    print(f"\n[{brand}] files={len(fl)}")
    for p in fl[:4]:
        blob = open(p, "rb").read()
        floats, code = extract(blob)
        name = os.path.basename(p)
        print(f"  {name:22s} bytes={len(blob):>8} code={code:>7} floats={len(floats)}")
        if floats:
            print("     top:", ", ".join(f"{v:g}" for v, c in floats.most_common(8)))
        for v, c in floats.items():
            rows.append({"brand": brand, "file": name, "value": v, "hits": c})
        summary.append({"brand": brand, "file": name, "bytes": len(blob), "code_bytes": code, "n_floats": len(floats)})

with open(os.path.join(REPO, "data", "cross_brand_literal.csv"), "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=["brand", "file", "value", "hits"]); w.writeheader(); w.writerows(rows)
with open(os.path.join(REPO, "data", "cross_brand_summary.csv"), "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=["brand", "file", "bytes", "code_bytes", "n_floats"]); w.writeheader(); w.writerows(summary)
print("\ndone", len(rows), "constant rows")
