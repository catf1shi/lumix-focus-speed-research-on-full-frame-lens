#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""徕卡：字面量池 → 字符串交叉引用（基址=0，文件偏移=虚拟地址）。
输出 每个关键字符串 被哪些代码位置引用，从而定位对应函数。"""
import os, csv, struct, collections, re
from capstone import *
from capstone.arm import ARM_REG_PC

REPO = r"C:\Users\ni\Doubao\chats\2026-12-07\new-chat-10\repo_lens_focus\lumix-focus-speed-research-on-full-frame-lens"
FW = os.path.join(REPO, "firmware", "leica", "SL-Lenses", "SLLens12.plf")

blob = open(FW, "rb").read()
print("bytes", len(blob))

# 1) 字符串表
strs = {}
for m in re.finditer(rb"[\x20-\x7e]{6,}", blob):
    strs[m.start()] = m.group().decode("ascii", "ignore")[:80]
print("strings", len(strs))

# 2) 线性 sweep 提取 LDR [PC] → 目标值
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
md.detail = True
CAP = min(len(blob), 0x500000)
pos, ins = 0, 0
xref = collections.defaultdict(list)   # 目标地址 -> [(code_addr)]
while pos < CAP - 1:
    ok = False
    for i in md.disasm(blob[pos:pos + 64], pos):
        ins += 1
        pos += i.size
        ok = True
        if i.mnemonic not in ("ldr", "ldr.w") or len(i.operands) < 2:
            continue
        mem = i.operands[1].mem
        if not mem or mem.base != ARM_REG_PC:
            continue
        t = i.address + 4 + mem.disp
        if t in strs:
            xref[t].append(i.address)
    if not ok:
        pos += 2
print("insns", ins, "refs to strings", sum(len(v) for v in xref.values()))

rows = []
for t, sites in sorted(xref.items(), key=lambda x: -len(x[1])):
    rows.append({"str_offset": hex(t), "text": strs[t], "n_refs": len(sites),
                 "sites": ",".join(hex(s) for s in sites[:8])})
with open(os.path.join(REPO, "data", "leica_string_xref.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["str_offset", "text", "n_refs", "sites"]); w.writeheader(); w.writerows(rows)
print("rows", len(rows))

print("\n=== 关键字符串引用位置 ===")
KEY = ["Driving timeout", "Aperture Init", "Missing Offset", "MotorVoltage",
       "Encoder reset", "PI Value", "FocusUnitDouble", "ProtocolParser", "Ramp null pointer"]
for t, sites in sorted(xref.items(), key=lambda x: -len(x[1])):
    txt = strs[t]
    if any(k in txt for k in KEY):
        print(f"  {hex(t):>8}  {txt[:70]:70s} sites={[hex(s) for s in sites[:6]]}")
