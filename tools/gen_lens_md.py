"""Generate notes/07_lens-by-lens.md from data/lens_full_analysis.csv"""
import csv, os
from collections import OrderedDict

REPO = r'C:\Users\ni\Doubao\chats\2026-12-07\new-chat-10\repo_lens_focus\lumix-focus-speed-research-on-full-frame-lens'
rows = list(csv.DictReader(open(os.path.join(REPO, 'data', 'lens_full_analysis.csv'), encoding='utf-8-sig')))

by = OrderedDict()
for r in rows:
    by.setdefault(r['brand'], []).append(r)

lines = ['# 07 · 逐支清单（全部固件）', '',
         '每支镜头的可测字段一览。数据源 `data/lens_full_analysis.csv`，由 `tools/lens_full_analysis.py` 生成。', '',
         '列说明：**段**=段数；**v16**=头部厂商字节；**ID**=0x20 型号 ID；**熵**=整文件熵；'
         '**bx**=Thumb 返回指令数（≥100 明文可逆，≤10 疑似压缩）；**名字串**=固件内置身份串。', '']

for brand, rs in by.items():
    lines.append(f'## {brand}（{len(rs)} 支）')
    lines.append('')
    lines.append('| 型号 | 文件 | 体积 | 段 | v16 | ID | 熵 | bx | 名字串 |')
    lines.append('|---|---|---|---|---|---|---|---|---|')
    for r in rs:
        size = f"{int(r['bytes']):,}"
        seg = r.get('segments') or '-'
        lines.append('| {} | {} | {} | {} | {} | {} | {} | {} | {} |'.format(
            r['model'], r['file'], size, seg, r.get('v16', ''),
            r.get('model_id', ''), r.get('ent_mean', ''), r.get('bx_lr', ''),
            (r.get('name_string') or '—')))
    lines.append('')

lines += ['## 汇总', '',
          '- 总行数：%d（含共用固件的重复型号行）' % len(rows),
          '- 段数分布：2 段 60 / 3 段 17 / 4 段 2 / 44 段 1',
          '- 厂商字节：`03 07` 62 / `02 07` 17 / `01 07` 1',
          '- 带可见 RTOS 任务名的：8 支（全部为松下）',
          '- `bx_lr ≥ 100`（明文可逆）：47 支；`≤ 10`（疑似压缩）：33 支',
          '',
          '## 关于"压缩"的判定（重要，未结案）',
          '',
          '对 80 支全部扫描，`78 9C` / `78 01` / `78 DA` 字节串在每支里都能找到，'
          '但在 33 支低 `bx_lr` 样本上按 zlib（wbits 15 / -15 / 31 / 47）解压**全部失败**。',
          '',
          '结论：这些 `78 xx` 更可能是代码区里的普通字节，不是固件段的 zlib 流头。'
          '压缩算法仍未确定，下一步应比对"同一型号不同版本"或"同段在带符号/不带符号两支之间"的'
          '字节长度差，用长度账推定是压缩还是加壳。',
          '',
          '工具：`tools/decompress_test.py`，结果见 `data/decompress_report.csv`。']

p = os.path.join(REPO, 'notes', '07_lens-by-lens.md')
open(p, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines))
print('written', p, len(lines), 'lines')
