#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""代码区识别（连续解码链）+ 浮点常量池提取。"""
import os, csv, struct, collections
from capstone import *

REPO = r"C:\Users\ni\Doubao\chats\2026-12-07\new-chat-10\repo_lens_focus\lumix-focus-speed-research-on-full-frame-lens"
FW = os.path.join(REPO, "firmware")
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)

def load_plf(fname):
    for root, _, fs in os.walk(FW):
        for f in fs:
            if f.lower() == fname.lower():
                return open(os.path.join(root, f), "rb").read()
    return None

def code_runs(code, minlen=96):
    runs, pos, start, ln = [], 0, None, 0
    while pos < len(code) - 1:
        hit = False
        for ins in md.disasm(code[pos:pos + 64], 0):
            if start is None:
                start = pos
            pos += ins.size
            ln += ins.size
            hit = True
        if not hit:
            if ln >= minlen and start is not None:
                runs.append((start, pos))
            start, ln = None, 0
            pos += 2
    if ln >= minlen and start is not None:
        runs.append((start, pos))
    return runs

segs = list(csv.DictReader(open(os.path.join(REPO, "data", "segment_map.csv"), encoding="utf-8-sig")))
pan = [s for s in segs if s["brand"] == "panasonic"]

by_model = collections.defaultdict(list)
for s in pan:
    by_model[s["model"]].append((s["file"], int(s["start"]), int(s["end"])))

const_models = collections.defaultdict(set)
const_meta = {}
seg_rows = []
mask_hits = collections.Counter()
MASKS = {0x03FFFFFF: "26bit", 0x00FFFFFF: "24bit", 0x0FFFFFFF: "28bit", 0x0FFF: "12bit", 0x3FFF: "14bit"}

cache={}
for model, rngs in sorted(by_model.items()):
    blob = None
    if rngs:
        fn = rngs[0][0]
        blob = cache.get(fn)
        if blob is None:
            blob = load_plf(fn); cache[fn]=blob
    if not blob:
        print("skip", model); continue
    total_code = 0
    for (fn,a, b) in rngs:
        code = blob[a:b]
        if len(code) < 2048: continue
        runs = code_runs(code)
        if not runs: continue
        runs.sort(key=lambda r: r[1] - r[0], reverse=True)
        for (s0, e0) in runs[:2]:
            seglen = e0 - s0
            if seglen < 4096: continue
            total_code += seglen
            seg_rows.append({"model": model, "file_offset": hex(a + s0), "len": seglen})
            chunk = code[s0:e0]
            seen = set()
            for off in range(0, len(chunk) - 3, 4):
                u = struct.unpack_from("<I", chunk, off)[0]
                if u in MASKS: mask_hits[(model, u)] += 1
                v = struct.unpack_from("<f", chunk, off)[0]
                if not (1e-4 <= abs(v) <= 1e5): continue
                k = round(v, 6)
                if k in seen: continue
                seen.add(k)
                const_models[k].add(model)
                const_meta.setdefault(k, hex(a + s0 + off))
    print(f"  {model}: code {total_code}")

print("models with code:", len(set(r["model"] for r in seg_rows)))

out = [{"value": k, "n_models": len(ms), "first_offset": const_meta[k], "models": ",".join(sorted(ms))}
       for k, ms in sorted(const_models.items(), key=lambda x: -len(x[1]))]

with open(os.path.join(REPO, "data", "code_float_pool.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["value", "n_models", "first_offset", "models"]); w.writeheader(); w.writerows(out)
with open(os.path.join(REPO, "data", "code_regions.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["model", "file_offset", "len"]); w.writeheader(); w.writerows(seg_rows)

print("\nfloats:", len(out))
print("\n=== <=5 models ===")
for r in out:
    if r["n_models"] <= 5:
        print(f"  {r['n_models']}m {r['value']:<12g} {r['models'][:60]}")
print("\n=== >=6 models ===")
for r in [r for r in out if r["n_models"] >= 6][:30]:
    print(f"  {r['n_models']}m {r['value']:<12g}")
print("\n=== mask ===")
agg = collections.Counter()
for (m, u), c in mask_hits.items(): agg[u] += c
for u, c in agg.most_common(6): print(f"  0x{u:08X} {MASKS[u]} {c}")
