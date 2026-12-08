#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""跨品牌：架构识别 + 代码区体量 + literal pool 常量（L 卡口五家横比）。"""
import os, csv, struct, collections
from capstone import *

REPO = r"C:\Users\ni\Doubao\chats\2026-12-07\new-chat-10\repo_lens_focus\lumix-focus-speed-research-on-full-frame-lens"
FW = os.path.join(REPO, "firmware")

ARCHS = {
    "thumb": (CS_ARCH_ARM, CS_MODE_THUMB),
    "arm":   (CS_ARCH_ARM, CS_MODE_ARM),
    "a64":   (CS_ARCH_ARM64, CS_MODE_ARM),
}

def probe(blob, limit=1 << 20):
    data = blob[:limit]
    best = None
    for name, (arch, mode) in ARCHS.items():
        md = Cs(arch, mode)
        total, pos, ln, runs = 0, 0, 0, 0
        while pos < len(data) - 1:
            ok = False
            for ins in md.disasm(data[pos:pos + 64], pos):
                pos += ins.size; ln += ins.size; total += ins.size; ok = True
            if not ok:
                if ln >= 128: runs += 1
                ln = 0; pos += 4 if name != "thumb" else 2
        rate = total / len(data)
        if best is None or rate > best[1]:
            best = (name, rate)
    return best

def main():
    files = []
    for brand in ("panasonic", "sigma", "leica", "samyang", "viltrox"):
        root = os.path.join(FW, brand)
        if not os.path.isdir(root): continue
        picked = 0
        for r, _, fs in os.walk(root):
            for f in fs:
                if f.lower().endswith(".plf") and picked < 6:
                    files.append((brand, f, os.path.join(r, f)))
                    picked += 1
    rows = []
    for brand, f, p in files:
        blob = open(p, "rb").read()
        name, rate = probe(blob)
        rows.append({"brand": brand, "file": f, "bytes": len(blob),
                     "best_arch": name, "decode_rate": round(rate, 3)})
        print(f"  {brand:10s} {f:20s} {len(blob):>9}  {name:6s} rate={rate:.3f}")
    with open(os.path.join(REPO, "data", "cross_brand_arch.csv"), "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=["brand", "file", "bytes", "best_arch", "decode_rate"])
        w.writeheader(); w.writerows(rows)

main()
