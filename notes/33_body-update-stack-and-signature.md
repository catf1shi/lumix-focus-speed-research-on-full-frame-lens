# 33 · 机身侧更新库与「plf 到底有没有签名」

> 承接 notes/32 留下的唯一悬念：刷写会不会被签名或版本门挡住。
> **结论：plf 未签名、未加密、无校验；机身有 `ecdsa-p256` 串但其代码不在主 app 里。**

---

## 1. 机身里有一套完整的「lgn」低层更新库

`0x1E0CB00–0x1E0D580` 这段 rodata 密集列出模块名，全部以 `lgn_` 开头：

| 模块 | 推测职责 |
|---|---|
| `lgn_asic_api.c` | ASIC 访问 |
| `lgn_bufman_api.c` | 缓冲区管理 |
| `lgn_dmsupdate.c` | DMS 单元更新 |
| `lgn_dvfs_ctrl.c` | DVFS 频率控制 |
| `lgn_freeruntime_api.c` | 运行时内存 |
| `lgn_memcnv.c` | 内存转换 |
| `lgn_nand_api.c` | **NAND 读写** |
| `lgn_plfupdate.c` | **plf（镜头固件）更新** |
| `lgn_serialnum_api.c` | **序列号 API** |
| `lgn_strbupdate.c` | STB 更新 |
| `lgn_string.c` | 字符串处理 |
| `lgn_xlrupdate.c` | **XLR（镜头串行链路）更新** |
| `DJlgn_updupdate_nand.c` | 升级流程 + NAND |

**`lgn_xlrupdate.c` 与 `lgn_plfupdate.c` 并存 ⇒ 镜头固件是通过 XLR 串行链路写进镜头的（与 notes/23 的同步链路同一条）。**

## 2. NAND 分区表（同一段 rodata）

```
loader1   loader2   loader3
program   storage
eep_ow_a  eep_ow_b  eep_adj  eep_fix  eep_act_a  eep_act_b  eep_exp_a  eep_exp_b
history   lens_hist
wifi_info wifi2_info menu_save
kizu_data vkizu_data
lut_data  lut2_data  grid_data
usbcharge
```

**`lens_hist` 是独立分区** —— 镜头更新历史单独持久化，机身在刷镜头固件时会读写它。**`eep_act_a/b`、`eep_exp_a/b` 是两组备份的 EEPROM 区（A/B 冗余）。**

## 3. 有 `ecdsa-p256`，但它的代码不在主 app

```
0x1E0D140  "panasonic"
0x1E0D150  "ecdsa-p256"
```

**这两个串紧邻，明显是「厂商 = panasonic，算法 = ecdsa-p256」的签名验证参数表。**

**但：整页 `0x11E859000` 的 ADRP 引用次数 = 0。**

- 对比：`0x11E850000` 页（`vRead*Data` 串）有 2 处 `adrp+add`，其中一处 `add #0x480` 精确命中 `readOISmovableMovie` 串 —— 说明**引用机制本身是好的**；
- 所以 `0x11E859000` 页（含 `LENS-UPDATE-FILE-SOF:`、`lgn_plfupdate.c`、`ecdsa-p256`）**确实没有任何代码引用**。

**⇒ 这些字符串所在模块的代码不在主 app 镜像里。** 与 notes/30 的死代码现象同源。

**⇒ 推断：镜头固件更新在独立的 loader / 更新分区里执行，主 app 只负责「把文件放到位置、通知、重启」。签名验证（若有）发生在那一层，静态分析主 app 看不到。**

## 4. plf 本体：未签名、未加密（量化证据）

对 S-E2470（452,161 B）做 64 字节窗口熵扫描：

| 检查 | 结果 |
|---|---|
| 64 B 窗口熵 ≥ 7.5 的位置 | **0 处** |
| 全文件 256 B 窗口最高熵 | **6.7** |
| 4 KB 块熵 ≥ 7.0 的比例 | 极低（尾部为 4–6.7） |

**P-256 签名是 64 字节近随机数据，熵必然接近 8.0。全文件找不到任何这样的块。**

**⇒ plf 内没有签名、没有加密块。**

**三条独立证据合一：**

1. 无 CRC32 表 / 无校验串 / 9 组试算全否（notes/31）；
2. 无 64 B 高熵块（本篇）；
3. 容器是明文 ARM Thumb，可直接反汇编（notes/08–21）。

**⇒ 内容完整性层面，改 1 字节的 plf 不会被拒。**

## 5. 所以补丁的风险只剩「版本门」

| 检查项 | 结论 | 依据 |
|---|---|---|
| 型号匹配 | 通过 | 三处 `0x4006` 未改（notes/32） |
| 内容校验 | 通过 | 无 CRC/无签名/无加密 |
| 加密 | 不适用 | 明文 |
| **版本号** | **未知** | 包头无差异化版本字段 |

**⇒ 只剩「机身是否要求版本号递增」这一个未知。**

## 6. 一个可验证的推断

`lens_hist` 分区独立存在 ⇒ 机身**记录每次镜头固件更新的版本**。若如此，机身有能力比较「待刷版本 vs 记录版本」，这使版本门**很可能真实存在**。

**但注意：本仓库只有 V020 一个版本，无法构造「更高版本号」。** 因此：

- 若版本门存在且严格 → 只能靠改文件名或 `0x16/0x17` 试探（风险中等）；
- 若版本门只在「低于当前」时拒绝，同版本允许重刷 → 补丁可直接刷入。

**两种情况只能靠实机一次尝试区分，静态分析到此为止。**
