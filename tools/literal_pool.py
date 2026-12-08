#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""只从 LDR Rd,[PC,#imm] 的 literal pool 提取常量 —— 过滤掉代码字节误判。"""
import os, csv, struct, collections
from capstone import *
from capstone.arm import ARM_REG_PC

REPO = r"C:\Users\ni\Doubao\chats\2026-12-07\new-chat-10\repo_lens_focus\lumix-focus-speed-research-on-full-frame-lens"
FW = os.path.join(REPO, "firmware")

md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
md.detail = True

def load_by_name(fname):
    for root, _, fs in os.walk(FW):
        for f in fs:
            if f.lower() == fname.lower():
                return open(os.path.join(root, f), "rb").read()
    return None

def decode_linear(code):
    """线性 sweep：逐条解码，失败跳 2 字节，返回 (chunk列表, 连续区间)。"""
    ins_list, pos, start, ln = [], 0, None, 0
    runs = []
    while pos < len(code) - 1:
        ok = False
        for ins in md.disasm(code[pos:pos + 64], pos):
            ins_list.append(ins)
            if start is None: start = pos
            pos += ins.size
            ln += ins.size
            ok = True
        if not ok:
            if ln >= 128 and start is not None: runs.append((start, pos))
            start, ln = None, 0
            pos += 2
    if ln >= 128 and start is not None: runs.append((start, pos))
    return ins_list, runs

segs = list(csv.DictReader(open(os.path.join(REPO, "data", "segment_map.csv"), encoding="utf-8-sig")))
by_model = collections.defaultdict(list)
for s in segs:
    if s["brand"] == "panasonic":
        by_model[s["model"]].append((s["file"], int(s["start"]), int(s["end"])))

pool_models = collections.defaultdict(set)
pool_meta = {}
pool_kind = {}
seg_rows = []
cache = {}

for model, rngs in sorted(by_model.items()):
    fn = rngs[0][0]
    blob = cache.get(fn) or load_by_name(fn)
    cache[fn] = blob
    if not blob: continue
    code_total = 0
    for (fn_, a, b) in rngs:
        code = blob[a:b]
        if len(code) < 4096: continue
        ins_list, runs = decode_linear(code)
        for (s0, e0) in sorted(runs, key=lambda r: r[1] - r[0], reverse=True)[:2]:
            if e0 - s0 < 4096: continue
            code_total += e0 - s0
            seg_rows.append({"model": model, "file_offset": hex(a + s0), "len": e0 - s0})
            for ins in ins_list:
                if ins.address < s0 or ins.address >= e0: continue
                if ins.mnemonic not in ("ldr", "ldr.w") or len(ins.operands) < 2: continue
                mem = ins.operands[1].mem
                if not mem or mem.base != ARM_REG_PC: continue
                tgt = ins.address + 4 + mem.disp
                if tgt + 4 > len(code): continue
                raw = code[tgt:tgt + 4]
                fv = struct.unpack("<f", raw)[0]
                iv = struct.unpack("<i", raw)[0]
                uv = struct.unpack("<I", raw)[0]
                kind = "int"
                if 1e-4 <= abs(fv) <= 1e5 and (abs(fv) < 1e-3 or abs(fv) > 1e3):
                    kind = "float"
                elif abs(iv) < 1e6:
                    kind = "int"
                else:
                    kind = "addr"
                pool_models[(model, kind, round(fv, 6) if kind == "float" else iv)].add(model)

# 汇总 float
fvals = collections.defaultdict(set)
for (m, k, v), ms in pool_models.items():
    if k == "float": fvals[v].add(m)

out = [{"value": v, "n_models": len(ms), "models": ",".join(sorted(ms))} for v, ms in sorted(fvals.items(), key=lambda x: -len(x[1]))]

with open(os.path.join(REPO, "data", "literal_pool_float.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["value", "n_models", "models"]); w.writeheader(); w.writerows(out)

print("float constants in literal pool:", len(out))
print("\n=== >=6 models (platform) ===")
for r in out:
    if r["n_models"] >= 6:
        print(f"  {r['n_models']}m  {r['value']:<14g}")
print("\n=== 3-5 models ===")
for r in out:
    if 3 <= r["n_models"] <= 5:
        print(f"  {r['n_models']}m  {r['value']:<14g}  {r['models'][:50]}")
