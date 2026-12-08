# 编码: utf-8
# 基址确认 + 字段名零引用 + 可改点字节取证
# 结论: 松下 PLF 加载基址 = 0x08000000; VA = 基址 + file_offset
import os, struct

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 0x08000000

def load(sub, name):
    for r, _, fs in os.walk(os.path.join(R, "firmware", sub)):
        for f in fs:
            if f.lower() == name.lower():
                return open(os.path.join(r, f), "rb").read()
    raise FileNotFoundError(name)

def count_value(b, v):
    """全文件按 4 字节对齐搜 32 位值"""
    n = 0
    for i in range(0, len(b) - 3, 4):
        if struct.unpack_from("<I", b, i)[0] == v:
            n += 1
    return n

def main():
    pan = load("panasonic", "4006V020.plf")
    print("=== 1. 基址对照（裸偏移 vs +0x08000000）===")
    print(f"{'file off':>10} {'裸':>6} {'+基址':>8}")
    for off in (0x042BC0, 0x035BAC, 0x0343C8, 0x042230, 0x018558, 0x0006E5):
        print(f"  0x{off:06X} {count_value(pan, off):6d} {count_value(pan, BASE + off):8d}")

    print("\n=== 2. 字段名是否被引用（零引用=旁挂字典）===")
    KEYS = [b"FocDrv", b"TrgtPos", b"DrvVel", b"ZmPosTrk", b"FocJmp",
            b"WstOL", b"IntFreq", b"DrvActGrFeqID", b"ActGr", b"PICnt",
            b"IrsJmp", b"Vel2x16"]
    for k in KEYS:
        o = pan.find(k)
        if o < 0:
            continue
        n = count_value(pan, BASE + o)
        print(f"  {k.decode():14s} 名字@0x{o:06X} 绝对0x{BASE+o:08X} 引用={n}")

    print("\n=== 3. 可改点原始字节 ===")
    SITES = [(0x08042F70, 2, "movs r0,#0xf -> str [r6,#0x10]"),
             (0x08042FD6, 4, "add.w r0,sl,#0x28"),
             (0x08042FA0, 2, "movs r3,#0xe"),
             (0x08042FA2, 2, "movs r2,#3"),
             (0x08042FA6, 2, "movs r0,#0x21  cmd"),
             (0x08042F6E, 2, "movs r5,#2")]
    for va, ln, note in SITES:
        off = va - BASE
        print(f"  VA 0x{va:08X}  FILE 0x{off:06X}  bytes={pan[off:off+ln].hex().upper()}  {note}")

if __name__ == "__main__":
    main()
