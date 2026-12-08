# L-Mount Lens Firmware Research

**L 卡口镜头侧固件的资料库与基础数据集。**

> 段级解剖与版本差分：`notes/08`、`notes/09`
>
> **内核级结论（最重要）：`notes/10_rtos-kernel-evidence.md` —— 五家镜头固件跑同一个 μT-Kernel 实时内核，AF 由 CYC 节拍 + DTQ 队列驱动。**

不绑定任何机身型号。目标是给两类工作提供可复跑的基础数据：

1. **相机固件调优 / 逆向**：机身侧镜头管理、镜头更新流程、厂商分支判定，需要知道镜头包里到底有什么。
2. **镜头固件开发 / 分析**：每支镜头的固件结构、任务模型、驱动与稳像实现、可反汇编程度。

仓库只做**采集、解析、对照、归档**，不提供刷写工具，不涉及任何签名绕过。

---

## 已收录：81 支镜头固件

| 品牌 | 条目 | 唯一固件 | 格式 | 版本 | 打包粒度 |
|---|---|---|---|---|---|
| Panasonic | 17 | 17 | `.plf` 3 段 | V2.0 全系 | 一镜一包 |
| Sigma | 61 | 52 | `.plf` 2 段（50）/ 4 段（2） | 各自最新 | 一镜一包 |
| Leica | 1 | 1 | `.plf` 44 段 | v12 | **全系合包**（17 型号 / 44 条目） |
| Samyang | 1 | 1 | `.plf` 2 段 | v3.60 | 一镜一包 |
| Viltrox | 6 | 1 | `.plf` 2 段（加密） | AF 16mm F1.8 L V2.0 | 一镜一包（仅 1 支有 SD 包） |

五家实测全部是 `LENS-UPDATE-FILE-SOF:` 容器 —— 这是 L 卡口联盟级的镜头固件格式，
不是某一家私有。

---

## 目录

```
firmware/<brand>/<model>/<file>     原始官方包，未修改
notes/NN_<topic>.md                 研究笔记，编号即阅读顺序
data/lens_capability.csv            每支镜头的能力矩阵（核心数据表）
data/lens_full_analysis.csv         逐支深度分析（40 列：头字段/段/任务/字符串/熵）
data/segment_map.csv                段级解剖（877 段：起止/占比/类别/熵/代码密度）
data/segment_profile.csv            8 KB 窗口剖面（8578 行）
data/cross_model_diff.csv           同档位横向差分（420 桶）
data/skeleton_map.csv               公共骨架/参数分界（704 个 4KB 窗口）
data/rtos_evidence.csv              RTOS 证据串（491 条）
data/magic_scan.csv                 容器 magic 扫描
data/lzma_test.csv                  LZMA/XZ 解压测试（2015 偏移全失败）
data/strings_by_lens.csv            逐支可打印串（25116 条）
data/firmware_tree.csv|txt          文件清单与目录树
data/*_probe.csv, sigma_index.json  原始探测结果与型号映射
tools/*.py                          采集与解析脚本，全部可复跑
```

品牌目录：`panasonic` / `sigma` / `leica` / `samyang` / `viltrox`。
型号目录用官方型号名（松下 `S-R2060`，适马 `Art_20mm_F1_4_DG_DN`，徕卡 `SL-Lenses`）。

---

## 核心数据表：`data/lens_capability.csv`

每行一支镜头，列只放**从固件本身能直接读出的事实**，不含机身侧推断：

| 列 | 含义 |
|---|---|
| `bytes` / `segments` / `eoh_off` | 体积、段数、EOH 标记偏移 |
| `vendor_16` / `f18` | 头部厂商字节与结构常量（区分四方言的关键） |
| `model_id` | `0x20` 处 u32 BE 型号 ID |
| `tsk` / `dtq` / `sem` | 可见的 RTOS 任务 / 消息队列 / 信号量符号数量 |
| `dfd` | `EXP1_TSK`/`EXP2_TSK` 命中数（DFD 双曝光的任务层证据） |
| `ois` | OIS 任务族命中数 |
| `bluetooth` | `BLCOM` 任务族命中数（镜头侧蓝牙栈） |
| `uart` / `spi` | 串行与 SPI 子接口标志 |
| `segm` | 段内自描述标记 `PSLFDH`/`HDFLSP`/`PSLFDI`/`EOPSLF` |
| `bx_lr` / `arm64_ret` | ARM32 Thumb 返回 / ARM64 返回指令数（判断架构与是否压缩） |
| `hi_ent` | 高熵 4 KiB 块数量（压缩/加密区规模） |
| `name_string` | 固件内置的型号名字串（身份锚点） |

**用法**：查某支镜头是否有 DFD 任务层、是否有稳像任务、代码是否明文可逆，
直接按 `brand` + `model` 过滤即可。

---

## 十条已证事实

1. `.plf` 是联盟五家共用容器：松下、适马、三阳、徕卡、唯卓仕首字节与尾标记完全一致。
2. 容器明文、不加密、不压缩（段 1 可直接反汇编）；解析它不需要密钥。
3. 五家是同一容器的五种方言：`0x16` = `02 07`（松下）/ `03 07`（适马、三阳）/ `01 07`（徕卡）/
   `06 07`（唯卓仕）。唯卓仕的 `0x18` 常量与徕卡相同（59915）。
4. 段数是方言的一部分：松下恒 3、适马 2 或 4、三阳 2、徕卡 44、唯卓仕 2。
5. 打包粒度两种：一镜一包（松下/适马/三阳）与全系合包（徕卡）。
6. 松下是唯一在固件里带完整 RTOS 符号的厂商：9 个具名任务（`INITIAL / DATA_LATCH / TRANS / EXP1 / EXP2 / BLCOM / CMD / USER / OIS_TSK`），跨 17 支中的 8 支。
7. `EXP1_TSK`/`EXP2_TSK` 只出现在松下固件里 → **DFD 双曝光是松下自有实现，不是联盟标准**。
8. 三阳与适马固件平台同源：`0x16`、`0x18`、段数、EOH、型号 ID 区间逐项吻合。
9. 镜头 MCU 是 ARM32 / Thumb-2（`0x10038075`、`0x10061A6D` 带 Thumb 位；`bx lr` 普遍存在；`ret` 为 0）。
10. 型号 ID 编码两家不同：松下用焦距码（`20 60` = 20-60mm），适马/三阳用流水号（`0x25003–0x27801`）。
11. 唯卓仕在 EOH 后额外写厂商名与型号串：`LENS-UPDATE-FILE-EOH:Viltrox` + `AF 16/1.8 L` + 14 位时间戳
    `20261123000000`；数据区为密文（`bx_lr` = 5），无任何 RTOS 符号。

---

## 已知盲区（写清楚，不假装完整）

- **符号被 strip ≠ 无该硬件**。适马 52 支、三阳 1 支的 `tsk` 全为 0，因此矩阵里它们的
  `ois` / `bluetooth` 也是 0 —— 但这只代表"固件里看不到符号"，不代表镜头没有防抖或蓝牙。
  适马 `100-400 DG DN OS`、`70-200 DG DN OS` 显然有 OS，需要靠实物规格、EXIF 或通信抓包补证。
- 33 支固件 `bx_lr ≤ 10`，代码段疑似压缩/加壳。已对 80 支全量试过 zlib
  （wbits 15 / -15 / 31 / 47），**全部解压失败**；`78 9C` 的命中更像代码字节而非流头。算法仍未定。
- 徕卡合包 44 段与"17 个型号"的对应只定位到名字串，段索引表尚未完整解析。
- `.plf` 头里 `0x18`、`0x1a`、`0x24` 三个字段的语义仍属推测（结构常量 / 镜头族 / 版本）。
- Viltrox 站内 6 支 L 卡口仅 1 支（16mm F1.8 L）提供 SD 卡 `.plf`，其余 5 支只在电脑客户端内；
  该站下载走 4 位图形验证码（`Customer/FileDownloadVerifyPass`），只能用浏览器会话取图识别。

---

## 复跑

```bash
python tools/plf_probe.py <dir> <out.csv>     # 容器头 / 符号 / 熵
python tools/lens_capability.py               # 重建 data/lens_capability.csv
python tools/harvest_sigma.py                 # 重抓适马（详情页 → 许可片段 → 直链）
python tools/build_repo.py                    # 重建品牌/型号目录树
```

各厂商的确切抓取路径记录在 `notes/` 与 `firmware/<brand>/README.md` 里。

---

## 合法性

所有固件均为厂商公开发布的官方更新包，仅用于互操作研究与本地设备分析。
仓库不提供刷写工具、不提供绕过签名的办法。刷写请走厂商官方流程。
