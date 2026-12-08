# 编码: utf-8
# 命令分发器抽取 + 对焦请求构造函数反汇编
# 用法: python tools/cmd_dispatch.py [S-型号] [起址hex] [止址hex]
#   默认 S-E2470 (4006V020.plf), 0x08042A00 - 0x08043000
import os, sys, csv
from capstone import *

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 0x08000000
TYPECODE = {"S-E100": "4013", "S-R2060": "400B", "S-R70300": "400D", "S-X50": "4003",
            "S-S50": "400E", "S-S18": "4011", "S-S24": "400F", "S-S35": "4010",
            "S-S85": "400C", "S-E2470": "4006", "S-E70200": "4008", "S-R1428": "4012",
            "S-R1635": "4007", "S-R1840": "4016", "S-R24105": "4001", "S-R28200": "4014",
            "S-R70200": "4002"}

def load_lens(model):
    tc = TYPECODE.get(model, model)
    for r, _, fs in os.walk(os.path.join(R, "firmware", "panasonic", model)):
        for f in fs:
            if f.lower() == (tc.lower() + "v020.plf"):
                return open(os.path.join(r, f), "rb").read(), f
    return None, None

def code_segs(fname):
    p = os.path.join(R, "data", "segment_map.csv")
    segs = []
    with open(p, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if row["file"] == fname and row["kind"] == "CODE":
                segs.append((int(row["start"]), int(row["end"])))
    return segs

def dispatch_hits(pan, segs):
    """抽取 case 序列里的 bl handler"""
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB); md.detail = True
    hits = []
    for s, e in segs:
        prev = None
        for ins in md.disasm(pan[s:e], BASE + s):
            if ins.mnemonic == "bl":
                hits.append((ins.address, ins.operands[0].imm))
            prev = ins
    return hits

def disasm_range(pan, start_va, end_va):
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB); md.detail = True
    s, e = start_va - BASE, end_va - BASE
    for ins in md.disasm(pan[s:e], BASE + s):
        print(f"  {ins.address:08X}  {ins.mnemonic:9s} {ins.op_str}")

def main():
    model = sys.argv[1] if len(sys.argv) > 1 else "S-E2470"
    start = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x08042A00
    end = int(sys.argv[3], 16) if len(sys.argv) > 3 else 0x08043000
    pan, fname = load_lens(model)
    if pan is None:
        print("未找到固件"); return
    print(f"[*] {model} / {fname}  基址 0x{BASE:08X}")
    print(f"[*] 反汇编 0x{start:08X} - 0x{end:08X}")
    disasm_range(pan, start, end)

if __name__ == "__main__":
    main()
