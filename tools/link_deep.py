#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""通讯层纵深：MCU/寄存器识别 + 关键日志字符串上下文 dump。"""
import os, re, zipfile, sys

REPO = r"C:\Users\ni\Doubao\chats\2026-12-07\new-chat-10\repo_lens_focus\lumix-focus-speed-research-on-full-frame-lens"
FW = os.path.join(REPO, "firmware")
STR = re.compile(rb"[\x20-\x7e]{5,}")

MCU = re.compile(rb"(TMPM\d+|TX0\d|TXZ|RL78|RX\d\d\d|SH7\d|RZ|S32K|STM32|MK\d|EFM32|CXD\d|MN\d\d|IICA[=:]|SCIF|SCI\d|SMR\d|BRR\d|SSR\d|SCR\d|TCA\d{4}|MAX\d{4}|AD\d{4}|TPS\d{4})")

def files():
    for root, _, fs in os.walk(FW):
        for f in fs:
            p = os.path.join(root, f); b = os.path.basename(root); low = f.lower()
            if low.endswith(".plf"):
                yield b, f[:-4], open(p, "rb").read()
            elif low.endswith(".zip"):
                try:
                    z = zipfile.ZipFile(p)
                    for n in z.namelist():
                        if n.lower().endswith(".plf"):
                            yield b, os.path.basename(n)[:-4], z.read(n)
                except Exception: pass

data = list(files())
print("models:", len(data))

print("\n=== MCU / 寄存器级 token ===")
hits = {}
for brand, model, blob in data:
    for m in MCU.finditer(blob):
        t = m.group().decode("ascii", "ignore")
        hits.setdefault(t, set()).add(model)
for t, ms in sorted(hits.items(), key=lambda x: -len(x[1])):
    print(f"  {len(ms):3d}m  {t}   e.g. {sorted(ms)[:3]}")

TARGETS = [
    b"Driving timeout", b"Available SPI Commands", b"ProtocolParser_Max_Impl",
    b"Packet Size Err", b"Foc_FreqActSet", b"SPI_Device with falling",
    b"I2C lock taken", b"F_Retry", b"2crc", b"SCIFlg", b"SIOFlg",
]
print("\n=== 上下文 dump (前后 192B) ===")
for brand, model, blob in data:
    if model not in ("S-E2470", "S-R70300", "SLLens12", "LAF35150F20", "V0220200", "S-R24105"):
        continue
    for t in TARGETS:
        for pos in [m.start() for m in re.finditer(re.escape(t), blob)][:2]:
            a, b = max(0, pos - 192), min(len(blob), pos + len(t) + 192)
            seg = blob[a:b]
            asc = "".join(chr(c) if 32 <= c < 127 else "." for c in seg)
            print(f"\n-- {brand}/{model} @0x{pos:06X}  {t.decode()}")
            print("   " + asc)
