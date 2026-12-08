"""Compare float parameter values across panasonic lenses: platform constants vs per-model calibration."""
import csv, os, struct
from collections import defaultdict

REPO = r'C:\Users\ni\Doubao\chats\2026-12-07\new-chat-10\repo_lens_focus\lumix-focus-speed-research-on-full-frame-lens'
rows = list(csv.DictReader(open(os.path.join(REPO, 'data', 'tuning_items.csv'), encoding='utf-8-sig')))

vals = defaultdict(dict)   # name -> model -> float
for r in rows:
    if r['next_kind'] != 'FLOAT_VALUE': continue
    v = float(r['word0_float'])
    name = r['name']
    vals[name].setdefault(r['model'], v)

models = sorted({r['model'] for r in rows})
wide = [(n, d) for n, d in vals.items() if len(d) >= 5]

same, diff = [], []
for n, d in wide:
    uniq = {round(v, 6) for v in d.values()}
    (same if len(uniq) == 1 else diff).append((n, d, uniq))

print(f'names with float values in >=5 models: {len(wide)}  (identical across models: {len(same)}, varying: {len(diff)})')
print('\n=== varying parameters (per-model calibration) ===')
for n, d, u in sorted(diff, key=lambda x: -len(x[1]))[:40]:
    s = '  '.join(f'{m}={d[m]:.4g}' for m in sorted(d))
    print(f'  {n:34s} n={len(d)} uniq={len(u)}  {s[:150]}')

print('\n=== identical parameters (platform constants) ===')
for n, d, u in sorted(same, key=lambda x: -len(x[1]))[:30]:
    print(f'  {n:34s} n={len(d)} value={list(u)[0]:.6g}')

with open(os.path.join(REPO, 'data', 'param_values.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.writer(fh)
    w.writerow(['name', 'n_models', 'n_distinct', 'class'] + models)
    for n, d in sorted(vals.items()):
        if len(d) < 2: continue
        u = {round(v, 6) for v in d.values()}
        w.writerow([n, len(d), len(u), 'CALIB' if len(u) > 1 else 'CONST'] +
                   [('%.6g' % d[m]) if m in d else '' for m in models])
print('\nparam_values.csv rows:', sum(1 for n, d in vals.items() if len(d) >= 2))
