# 编码: utf-8
# 按 Thumb 指令编码直接统计「结构体 + 固定偏移」访问点
# LDR Rt,[Rn,#imm5*4] = 0x6800 | (imm5<<6) | (Rn<<3) | Rt
# STR Rt,[Rn,#imm5*4] = 0x6000 | (imm5<<6) | (Rn<<3) | Rt
# 用法: python tools/site_scan.py [寄存器号=6] [偏移hex...]
import os, sys, struct

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = 0x08000000

def load(sub, name):
    for r, _, fs in os.walk(os.path.join(R, "firmware", sub)):
            for f in fs:
                if f.lower() == name.lower():
                    return open(os.path.join(r, f), "rb").read()
    raise FileNotFoundError(name)

def scan(b, kind, imm5, rn):
    base = (0x6800 if kind == "ldr" else 0x6000) | (imm5 << 6) | (rn << 3)
    out = {}
    for rt in range(8):
        v = base | rt
        bs = struct.pack("<H", v)
        i, locs = -1, []
        while True:
            i = b.find(bs, i + 1)
            if i < 0:
                break
            if i % 2 == 0:
                locs.append(i)
        if locs:
            out[rt] = locs
    return out

def main():
    rn = int(sys.argv[1], 16) if len(sys.argv) > 1 else 6
    offs = [int(x, 16) for x in sys.argv[2:]] or [0x10, 0x04, 0x00]
    pan = load("panasonic", "4006V020.plf")
    for off in offs:
        imm5 = off // 4
        for kind in ("ldr", "str"):
            res = scan(pan, kind, imm5, rn)
            total = sum(len(v) for v in res.values())
            print(f"\n{kind.upper()} [r{rn},#0x{off:02X}]  命中 {total}")
            for rt, locs in sorted(res.items()):
                print(f"  r{rt}: {len(locs)} 处 -> " + ", ".join(f"0x{BASE+x:08X}" for x in locs[:12]))

if __name__ == "__main__":
    main()
