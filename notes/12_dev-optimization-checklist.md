# 12 · 面向固件开发的对焦/追焦优化工作清单

本篇把前面 11 篇的结论落成**可执行清单**：哪些参数在哪、改哪个、影响什么、怎么先验证再动手。
不含具体刷机步骤（写坏有风险，且需要先在可回滚环境验证）。

---

## 1. 已坐实的三条机制（改动前提）

| 机制 | 证据 | 位置 |
|---|---|---|
| 镜头固件跑 μT-Kernel，AF 由 CYC 节拍 + DTQ 队列驱动 | `T-Kernel` banner、`TSK/SEM/DTQ/FLG/CYC` | `notes/10` |
| 焦点位置有 12bit 粗刻度与 26bit 细刻度，中间靠 `FocPosDiv12to26` 换算 | 符号 `FocPos12FocPos26FHP` | `notes/11` |
| 出厂调参项共 **19 个**，7 支变焦的固件里全部带字典 | `tuning_items.csv` | 本篇第 2 节 |

---

## 2. 19 个出厂调参项（`data/tuning_items.csv`）

7 支变焦（S-E2470 / S-E70200 / S-R1635 / S-R24105 / S-R28200 / S-R70200 / S-R70300）全部具备；
`tucCloseSapNo_Data` 仅 5 支具备。按作用分四组：

### A. 对焦与追踪（直接决定合焦率与追焦）

| 项 | 作用（按命名与上下文） |
|---|---|
| `tunLAF_Area_tbl` | **LAF 面积表**：AF 判定面积/搜索窗口 |
| `CtunTrk2Obj_tbl` | 追踪→目标映射表：追焦预测的核心 |
| `tucTrkDiv_tbl` | 追踪分度表：追踪量程的分档 |
| `WtucAllAdjAdrs_tbl` | 全部调整项地址表：所有调参项在参数区的索引 |
| `HtucApvel2Imode_tbl` | 光圈速度→Imode 映射 |
| `GtunImode2Step_tbl` | Imode→步数映射（**马达行程量化**） |
| `tunPos2Ev` | 位置→曝光值换算 |

### B. 光圈机构

| 项 | 作用 |
|---|---|
| `tucOpenSapNo_Data` / `tucCloseSapNo_Data` | 光圈开口数据（开/关两套） |
| `tucIRS_DrvStillOnlyStepIrsRingPos2Ev` | 静态拍摄时光圈环位置→Ev 的步进 |
| `tunLD_AVConversion` | 光圈值（AV）换算 |

### C. 防抖（与 AF 解耦的独立通路）

| 项 | 作用 |
|---|---|
| `ItunOIS_Gain_tbl` | OIS 增益表 |
| `JtunOIS_Angle_tbl` | OIS 角度表 |
| `tunOIS_Angle_tbl_Mov` | 移动状态下的角度表 |

### D. 数据与校准基础

| 项 | 作用 |
|---|---|
| `PtucLD_LensDataRefM` | 镜头数据参考模型（**对机身暴露的数据结构**） |
| `OtucLd_DirData` | 方向数据 |
| `StucLd_DevelopStep` | 显影/驱动步进参数 |
| `QtucBF_AdjData` / `RtucBF_AdjResultName` | BF 调整数据与结果名（**出厂标定结论**） |

---

## 3. 优化抓手（按收益/风险排序）

### 镜头侧（改镜头固件）

1. **`GtunImode2Step_tbl` / `HtucApvel2Imode_tbl`** —— 马达行程量化。放宽大步长可加快粗定位，
   代价是过冲与噪声。这是最直接的"对焦变快"路径。
2. **`tunLAF_Area_tbl`** —— 缩小判定面积可提高单点合焦精度，代价是弱光/低对比下降。
3. **`tucTrkDiv_tbl` / `CtunTrk2Obj_tbl`** —— 改追踪分度与目标映射，直接作用于追焦滞后。
4. **`tunPos2Ev` / `tunLD_AVConversion`** —— 位置/光圈换算的舍入方式，影响曝光与景深联动。

### 机身侧（改机身固件）

1. **`USER_CYC` 节拍** —— AF 采样频率的上限。缩短周期等于提高合焦收敛机会，
   但会挤占 `DATA_LATCH`/`OIS` 的时间片。
2. **`DATA_LATCH_TSK` 优先级** —— 位置数据锁存越靠前，AF 越"新鲜"。
3. **`CMD_DTQ` 队列深度** —— 连拍掉速的直接原因（`notes/10`）。
4. **合焦判据阈值** —— 12bit 判"到位"时对 26bit 的容差；放宽会更快合焦，代价是精度。

### 协同（双方都涉及）

- DFD/OIS 参数的下发顺序：`PtucLD_LensDataRefM` 是数据结构契约，改一侧要同步另一侧。

---

## 4. 先验证再改：不动固件的四条读法

1. **读 CYC 周期**：反汇编 `USER_CYC`/`OIS_CYC` 初始化路径，取定时器重载寄存器初值 → 得到真实节拍（毫秒级）。
2. **读 `FocPosDiv12to26` 函数体**：确认 12→26 是左移 14 还是带舍入 → 得到合焦量化误差的精确值。
3. **读 `WtucAllAdjAdrs_tbl`**：它是地址表，读出后能一次拿到 19 个调参项在参数区的实际偏移。
4. **读 `QtucBF_AdjData` / `RtucBF_AdjResultName`**：出厂标定结果，是"这支镜头原本的调校值"。

**当前卡点（如实记录）**：`tunLAF_Area_tbl` 等表名是字符串常量，
但对全库做"字面量池引用"扫描（`tools/symbol_refs.py`，7 基址候选 × 全部 4 字节对齐字）
命中为 **0**。说明这些表地址不是以绝对字面量存放，而是通过"基址寄存器 + 偏移"计算，
需要按 CODE 段反汇编（capstone，已可用）逐函数找 `ADD Rn, Rbase, #imm` 才能定位。

---

## 5. 风险与边界

- 直接改 `tbl` 数值并刷入，等于改出厂标定。**过冲、啸叫、失去近端/远端限位**是典型失败模式。
- 建议一律先在 RAM 注入或可回滚的测试镜像上验证，通过后再落盘。
- 本仓库只提供结构与参数清单，不提供刷机流程、不提供绕过签名的方法。
- 定焦 9 支的固件是**剥符号构建**：没有调参项字典，不代表没有这些参数，
  只是要从 CODE 段反汇编去推地址（见第 4 节第 3 条）。

---

## 6. 数据与工具

| 产物 | 说明 |
|---|---|
| `data/tuning_items.csv` | 9,690 条名字+后续字节记录，`class=TUNING` 为 19 个调参项 |
| `data/param_values.csv` | 116 个跨型号同名数值（**含噪声，仅作线索**） |
| `data/symbol_refs.csv` | 符号字符串偏移与字面量引用扫描结果（全 0，本身是结论） |
| `tools/tuning_dict.py` | 调参项字典解析 |
| `tools/param_values.py` | 跨型号数值对比 |
| `tools/symbol_refs.py` | 符号→字面量引用扫描 |
