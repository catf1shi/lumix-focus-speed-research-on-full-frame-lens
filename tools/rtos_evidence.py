"""Hunt T-Kernel / RTOS evidence strings across all plf, plus skeleton ratio per size class."""
import os, re, csv
from collections import defaultdict, Counter

REPO = r'C:\Users\ni\Doubao\chats\2026-12-07\new-chat-10\repo_lens_focus\lumix-focus-speed-research-on-full-frame-lens'
FW = os.path.join(REPO, 'firmware')

KW = ['T-Kernel', 'TKernel', 'muT', 'TK_', 'knl_', 'handler', 'memorypool', 'memory pool',
      'TSK', 'SEM', 'DTQ', 'MBX', 'FLG', 'CYC', 'ALM', 'DSP', 'PAD', 'MUTEX', 'RDV',
      'systick', 'SysTick', 'RTOS', 'FreeRTOS', 'ThreadX', 'uC/OS', 'OSEK', 'AUTOSAR', 'Nucleus',
      'task', 'Task', 'Scheduler', 'Cyclic']

rows = []
kw_hits = Counter()
brand_kw = defaultdict(Counter)
samples = defaultdict(list)
skeleton_ratio = defaultdict(lambda: [0,0])

for brand in sorted(os.listdir(FW)):
    bd = os.path.join(FW, brand)
    if not os.path.isdir(bd): continue
    for model in sorted(os.listdir(bd)):
        md = os.path.join(bd, model)
        if not os.path.isdir(md): continue
        for f in sorted(os.listdir(md)):
            if not f.lower().endswith('.plf'): continue
            p = os.path.join(md, f)
            d = open(p, 'rb').read()
            for m in re.finditer(rb'[ -~]{6,}', d):
                s = m.group().decode('ascii','ignore')
                for k in KW:
                    if k in s and len(s) < 96:
                        kw_hits[(brand,k)] += 1
                        brand_kw[brand][k] += 1
                        if len(samples[(brand,k)]) < 6 and (m.start(),s) not in samples[(brand,k)]:
                            samples[(brand,k)].append((m.start(), s))
                        rows.append([brand, f, m.start(), s[:120]])

print('=== keyword hits per brand ===')
brands = sorted(brand_kw)
kws = sorted({k for b in brands for k in brand_kw[b]}, key=lambda k: -sum(brand_kw[b][k] for b in brands))
hdr = '%-14s' % 'keyword' + ''.join('%-11s' % b for b in brands)
print(hdr)
for k in kws:
    vals = ''.join('%-11d' % brand_kw[b][k] for b in brands)
    if sum(brand_kw[b][k] for b in brands) >= 3:
        print('%-14s%s' % (k, vals))

print('\n=== representative strings (most telling) ===')
for k in ['T-Kernel','muT','handler','memorypool','knl_','TK_','Cyclic','RTOS']:
    for b in brands:
        for off, s in samples.get((b,k), [])[:3]:
            print(f'  [{b:9s}] @{off:<8d} {s}')

with open(os.path.join(REPO,'data','rtos_evidence.csv'),'w',newline='',encoding='utf-8-sig') as fh:
    w=csv.writer(fh); w.writerow(['brand','file','offset','string'])
    w.writerows(rows)
print('\nrtos_evidence rows', len(rows))
