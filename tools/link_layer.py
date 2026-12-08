#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""通讯层关键词扫描：从全部固件提取 SPI/I2C/时钟/帧/超时 相关字符串与常量。"""
import os, re, io, csv, zipfile, collections

REPO = r"C:\Users\ni\Doubao\chats\2026-12-07\new-chat-10\repo_lens_focus\lumix-focus-speed-research-on-full-frame-lens"
FW = os.path.join(REPO, "firmware")
OUT = os.path.join(REPO, "data", "link_keywords.csv")

GROUPS = {
    "BUS":   r"^.*(SPI|SIO|I2C|IIC|UART|SCI|SSC|serial|SERIAL|bus|BUS|CS_|_CS|SS_|MOSI|MISO|MISO|SCLK|clk_).*$",
    "CLOCK": r"^.*(CLK|CLOCK|PLL|DIV|div|Prescal|prescal|baud|BAUD|Freq|freq|FREQ|kHz|KHz|MHz|Mhz|Hz).*$",
    "FRAME": r"^.*(frame|Frame|FRAME|packet|Packet|PACKET|CRC|crc|checksum|CheckSum|CHECKSUM|parity|Parity|bitlen|BitLen|payload|Payload).*$",
    "TIME":  r"^.*(Timeout|timeout|TIMEOUT|retry|Retry|RETRY|Latency|latency|interval|Interval|period|Period|tick|Tick).*$",
    "PROTO": r"^.*(LSPI|L-Mount|LMount|LM_LENS|lens.*comm|COMM_|Comm_|_comm|protocol|Prot|PRTCL|CMD_|_CMD).*$",
}
PAT = {k: re.compile(v) for k, v in GROUPS.items()}

STR = re.compile(rb"[\x20-\x7e]{4,}")

def firmware_files():
    for root, _, files in os.walk(FW):
        for f in files:
            p = os.path.join(root, f)
            low = f.lower()
            brand = os.path.basename(root)
            if low.endswith(".plf"):
                yield brand, f[:-4], None, p
            elif low.endswith(".zip"):
                try:
                    zf = zipfile.ZipFile(p)
                    for n in zf.namelist():
                        if n.lower().endswith(".plf"):
                            yield brand, os.path.basename(n)[:-4], zf.read(n), p
                except Exception:
                    pass

rows = []
tok_models = collections.defaultdict(set)
tok_count = collections.defaultdict(int)

for brand, model, blob, path in firmware_files():
    if blob is None:
        blob = open(path, "rb").read()
    for m in STR.finditer(blob):
        s = m.group().decode("ascii", "ignore").strip()
        if not s:
            continue
        for g, pat in PAT.items():
            if pat.match(s.rstrip("\x00")):
                rows.append({"group": g, "brand": brand, "model": model,
                             "offset": hex(m.start()), "len": len(s), "token": s[:120]})
                tok_models[s[:120]].add(model)
                tok_count[s[:120]] += 1
                break

rows.sort(key=lambda r: (r["group"], -tok_count[r["token"]], r["token"]))
with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["group", "brand", "model", "offset", "len", "token"])
    w.writeheader(); w.writerows(rows)

print("rows:", len(rows), "unique tokens:", len(tok_count))
for g in GROUPS:
    sub = collections.Counter()
    for r in rows:
        if r["group"] == g:
            sub[r["token"]] += 1
    print(f"\n[{g}] {len(sub)} unique")
    for t, c in sub.most_common(30):
        print(f"   {c:4d} {len(tok_models[t]):3d}m  {t}")
