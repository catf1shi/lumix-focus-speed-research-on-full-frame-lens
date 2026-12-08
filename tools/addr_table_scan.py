#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""在松下固件里找"19 项调整地址表"候选：连续递增的 u32 偏移数组。"""
import os, csv, struct

REPO = r"C:\Users\ni\Doubao\chats\2026-12-07\new-chat-10\repo_lens_focus\lumix-focus-speed-research-on-full-frame-lens"
FW = os.path.join(REPO, "firmware")

def load(fn):
    for r, _, fs in os.walk(FW):
        for f in fs:
            if f.lower() == fn.lower():
                return open(os.path.join(r, f), "rb").read()
    return None

def scan(blob, min_n=14, max_span=0x200000):
    cands = []
    n = len(blob) // 4
    for start in range(0, n - min_n):
        vals = []
        base = start * 4
        prev = None
        ok = True
        for i in range(start, min(start + 64, n)):
            v = struct.unpack_from("<I", blob, i * 4)[0]
            if v > max_span or v < 0x10: ok = False; break
            if prev is not None and v < prev: break
            prev = v
            vals.append(v)
        if ok and len(vals) >= min_n:
            cands.append((base, len(vals), vals[:24]))
    # 去重：同一区域只留最长
    cands.sort(key=lambda c: -c[1])
    kept = []
    for c in cands:
        if all(abs(c[0] - k[0]) > 64 for k in kept):
            kept.append(c)
        if len(kept) >= 12: break
    return kept

for fn in ("4006V020.plf", "4008V020.plf", "4001V020.plf"):
    blob = load(fn)
    print(f"\n=== {fn} ({len(blob)} B) ===")
    for base, n, vals in scan(blob):
        print(f"  @0x{base:06X} n={n}  {vals[:10]}")
