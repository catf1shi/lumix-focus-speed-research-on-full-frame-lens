"""Strict identifier extraction: real symbol names, not random printable bytes."""
import csv, os, re
from collections import defaultdict, Counter

REPO = r'C:\Users\ni\Doubao\chats\2026-12-07\new-chat-10\repo_lens_focus\lumix-focus-speed-research-on-full-frame-lens'

# identifier: whole string is [A-Za-z_][A-Za-z0-9_]+ , length 5..48
ID_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_]{4,47}$')

COMM = ['BLCOM', 'CMD', 'UART', 'SPI', 'TRANS', 'LATCH', 'OIS', 'EXP', 'MBX', 'DTQ', 'FLG',
        'SEM', 'TSK', 'CYC', 'SUB', 'AF', 'FOCUS', 'ZOOM', 'IRIS', 'MOTOR', 'COM', 'I2C']

ids = defaultdict(set)
by_model = defaultdict(lambda: defaultdict(set))

for r in csv.DictReader(open(os.path.join(REPO, 'data', 'strings_by_lens.csv'), encoding='utf-8-sig')):
    s = r['string'].strip()
    if not ID_RE.match(s): continue
    # reject obvious random: >=50% chars are non-vowel consonant soup AND no underscore/camel
    if '_' not in s and not re.search(r'[a-z][A-Z]', s) and not re.match(r'^[A-Z]{2,}[a-z]', s):
        # keep only if it looks like an API name (all lower w/ underscores) or has digits
        if not re.match(r'^[a-z]{3,}([0-9A-Z]|_)', s):
            continue
    ids[r['brand']].add(s)
    by_model[(r['brand'], r['model'])][r['brand']].add(s)

print('=== distinct identifier-like strings per brand ===')
for b in sorted(ids):
    print(f'  {b:10s} {len(ids[b])}')

print('\n=== panasonic symbols (all distinct, grouped by comm relevance) ===')
pan = sorted(ids.get('panasonic', []))
comm_hits = [s for s in pan if any(k in s for k in COMM)]
print(f'panasonic keywords-relevant: {len(comm_hits)} / {len(pan)}')
for s in comm_hits[:120]:
    print('   ', s)

with open(os.path.join(REPO, 'data', 'symbols_strict.csv'), 'w', newline='', encoding='utf-8-sig') as fh:
    w = csv.writer(fh); w.writerow(['brand', 'symbol', 'n_models', 'models'])
    # count models containing each symbol
    for b in sorted(ids):
        for s in sorted(ids[b]):
            ms = [m for (bb, m) in by_model if bb == b and s in by_model[(bb, m)][b]]
            if not ms:
                # recompute
                ms = []
                for rr in csv.DictReader(open(os.path.join(REPO, 'data', 'strings_by_lens.csv'), encoding='utf-8-sig')):
                    if rr['brand'] == b and rr['string'].strip() == s and rr['model'] not in ms:
                        ms.append(rr['model'])
            w.writerow([b, s, len(ms), '|'.join(ms[:12])])
print('\nsymbols_strict rows written')
