#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""提取通讯外设标识符与时钟常量（徕卡带符号固件为主）。"""
import os, re, zipfile, collections

REPO = r"C:\Users\ni\Doubao\chats\2026-12-07\new-chat-10\repo_lens_focus\lumix-focus-speed-research-on-full-frame-lens"
FW = os.path.join(REPO, "firmware")
STR = re.compile(rb"[\x20-\x7e]{4,}")

SIO = re.compile(rb"(SC[0-3][A-Za-z]{2,}|SIO[a-zA-Z_]{2,}|SCI[a-zA-Z_]{2,}|UART[a-zA-Z_]{1,}|\w*[Bb]aud\w*|\w*BaudRate\w*|\w*Div\w*|\w*[Cc]lockRate\w*)")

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
cnt = collections.Counter(); models = collections.defaultdict(set)
for brand, model, blob in data:
    for m in SIO.finditer(blob):
        t = m.group().decode("ascii", "ignore")
        cnt[t] += 1; models[t].add(model)
print("=== 通讯外设标识符 ===")
for t, c in cnt.most_common(60):
    print(f"  {c:4d}  {len(models[t]):2d}m  {t}")

# 徕卡：Periph_Driver 区域 dump
print("\n=== 徕卡 驱动文件名/函数名 ===")
for brand, model, blob in data:
    if model != "SLLens12": continue
    for m in re.finditer(rb"D:\\Jenkins[^\x00-\x1f]{10,160}", blob):
        s = m.group().decode("ascii", "ignore")
        print(f"  0x{m.start():06X} {s}")
    print("\n=== 徕卡 'SIO'/'SC' 上下文 ===")
    for pat in (b"SIO", b"SIOFlg", b"SCIFlg", b"Foc_FreqActSet", b"IntFreq"):
        for pos in [m.start() for m in re.finditer(re.escape(pat), blob)][:2]:
            a, b = max(0, pos - 100), min(len(blob), pos + 160)
            seg = blob[a:b]
            asc = "".join(chr(c) if 32 <= c < 127 else "." for c in seg)
            print(f"  @0x{pos:06X} {pat.decode()}: {asc}")
