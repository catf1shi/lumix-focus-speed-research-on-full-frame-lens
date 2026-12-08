#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""反汇编徕卡带符号固件，提取外设基址簇（判断 MCU 寄存器映射与时钟/串口初始化）。"""
import os, csv, collections, zipfile, re
from capstone import *

REPO = r"C:\Users\ni\Doubao\chats\2026-12-07\new-chat-10\repo_lens_focus\lumix-focus-speed-research-on-full-frame-lens"
FW = os.path.join(REPO, "firmware")

def load_leica():
    for root, _, fs in os.walk(os.path.join(FW, "leica")):
        for f in fs:
            if f.lower().endswith(".plf"):
                return open(os.path.join(root, f), "rb").read()
    raise SystemExit("leica plf not found")

blob = load_leica()
print("blob", len(blob))

# 段表
segs = [r for r in csv.DictReader(open(os.path.join(REPO, "data", "segment_map.csv"), encoding="utf-8-sig"))
        if r["model"] == "SLLens12"]
print("segments:", len(segs))

md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
md.detail = False

periph = collections.Counter()
ram = collections.Counter()
lit_total = 0

for s in segs:
    a, b = int(s["start"]), int(s["end"])
    if b - a < 4096:
        continue
    code = blob[a:b]
    ldr_lit = 0
    for ins in md.disasm(code, 0):
        if ins.mnemonic == "ldr" and "[pc" in ins.op_str:
            ldr_lit += 1
        if ins.mnemonic in ("ldr", "mov", "movw", "add", "orr", "str") and "0x" in ins.op_str and "#" not in ins.op_str.split(",")[-1]:
            pass
    # 字面量池：取所有 4 字节对齐值
    for off in range(0, len(code) - 3, 4):
        v = int.from_bytes(code[off:off + 4], "little")
        if 0x40000000 <= v < 0x40100000:
            periph[v] += 1
        elif 0x20000000 <= v < 0x20040000:
            ram[v] += 1
        lit_total += 1

print("\n=== 外设区 0x4000_0000-0x400F_FFFF 高频地址（候选寄存器基址）===")
for v, c in periph.most_common(40):
    print(f"  {c:5d}  0x{v:08X}")

print("\n=== RAM 区高频地址 sample ===")
for v, c in ram.most_common(10):
    print(f"  {c:5d}  0x{v:08X}")
