# 编码: utf-8
# 组包发送函数反汇编 + 帧结构提取
# 帧 = 索引序列(5,6,7..0x1C) + 16 位字；参数块 r6+0x0F 起 9 字；数据块 r5+0 起
# 用法: python tools/frame_encode.py [S-型号] [起址hex] [止址hex]
import os, sys
from capstone import *

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 0x08000000
TYPECODE = {"S-E100": "4013", "S-R2060": "400B", "S-R70300": "400D", "S-X50": "4003",
            "S-S50": "400E", "S-S18": "4011", "S-S24": "400F", "S-S35": "4010",
            "S-S85": "400C", "S-E2470": "4006", "S-E70200": "4008", "S-R1428": "4012",
            "S-R1635": "4007", "S-R1840": "4016", "S-R24105": "4001", "S-R28200": "4014",
            "S-R70200": "4002"}

def load(model):
    tc = TYPECODE.get(model, model)
    for r, _, fs in os.walk(os.path.join(R, "firmware", "panasonic", model)):
        for f in fs:
            if f.lower() == tc.lower() + "v020.plf":
                return open(os.path.join(r, f), "rb").read()
    return None

def main():
    model = sys.argv[1] if len(sys.argv) > 1 else "S-E2470"
    start = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x0802DDCC
    end = int(sys.argv[3], 16) if len(sys.argv) > 3 else 0x0802DF00
    pan = load(model)
    if pan is None:
        print("未找到固件"); return
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB); md.detail = True
    s, e = start - BASE, end - BASE
    idx = []
    n = 0
    print(f"[*] {model}  {start:#010x}-{end:#010x}  基址 {BASE:#010x}")
    for ins in md.disasm(pan[s:e], start):
        n += 1
        m, o = ins.mnemonic, ins.op_str
        print(f"  {ins.address:08X}  {m:9s} {o}")
        # 记录 emit(index, u16) 模式
        if m in ("movs", "mov") and o.startswith("r0, #") and ins.address % 4 == 2:
            try:
                v = int(o.split("#")[1], 0)
                if 5 <= v <= 0x40:
                    idx.append((ins.address, v))
            except Exception:
                pass
        if m in ("pop", "pop.w") and "pc" in o:
            print("   <-- RET"); break
    if idx:
        print("\n[*] 疑似索引值序列：", " ".join(f"{v:#x}" for _, v in idx))
    print(f"[*] 共 {n} 条指令")

if __name__ == "__main__":
    main()
