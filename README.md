# Lumix Focus Speed Research — on Full-Frame Lenses

面向 **Panasonic DC-S5M2 / S5M2X（Milbeaut M20V）** 的自动对焦速度与合焦率研究，
研究对象是 **L 卡口全画幅镜头固件本体**（`LENS-UPDATE-FILE` / `.plf` 容器）。

本仓库的目的不是"调相机参数"，而是把镜头侧的执行器逻辑（focus drive、DFD 双曝光、
位置上报节拍）拆出来，判断"提高 AF 速度 / 合焦率"的改动到底能不能落在镜头侧，
以及联盟内不同厂商在同一容器里到底写了什么不同的东西。

---

## 目录约定

```
firmware/<brand>/<model>/<version file>     # 原始官方固件包，未修改
notes/NN_<topic>.md                        # 研究笔记，编号即阅读顺序
tools/*.py                                 # 可复跑的采集与解析脚本
data/*.csv, *.json                         # 结构化清单（供二次分析）
```

品牌目录一律小写：`panasonic` / `sigma` / `leica` / `samyang` / `viltrox` / `other`。
型号目录用厂商官方型号名（松下 `S-R2060` 这种短码，适马用焦距+光圈+系列名）。

---

## 已收录固件

| 品牌 | 支数 | 格式 | 版本 | 来源 |
|---|---|---|---|---|
| Panasonic（原厂 L 卡口全系） | 17 | `.plf`，3 段 | V2.0 | 官方 CGI `download_lmount.cgi` |
| Sigma（L 卡口在售全系） | 52 唯一（61 条目） | `.plf`，2 段 / 4 段 | 各自最新 | 官方 `/en/support/download/*.plf` |
| Leica（SL 全系合包） | 1（44 段 / 17 型号） | `.plf`，44 段 | v12 | `leica-camera.com/sites/default/files/SLLens12.plf` |
| Samyang | 1 | `.plf`，2 段 | v3.60 | `samyangtechmall.com/exec/front/Board/download` |
| Viltrox | 0 | `.vtx` / `.bin`（未取到） | — | `viltrox.com/pages/download-center-1` |

四家全部是 `LENS-UPDATE-FILE-SOF:` 容器，差异见 `notes/05_four-brand-plf.md`。

---

## 十条结论（截至本版）

1. **`.plf` 是 L 卡口联盟的共用镜头固件容器**，四家实测全部命中：
   松下、适马、三阳、徕卡的首字节都是 `LENS-UPDATE-FILE-SOF:`，尾标记 `-EOH:` 同样存在。
2. 容器**明文、不加密、不压缩**（段 1 可直接反汇编），因此任何 L 卡口机身的镜头更新流程
   都必须能解析它——这也解释了机身侧为什么会有 `lgn_plfupdate.c` 这样的通用模块。
3. **四家是同一容器的四种方言**：松下 `0x16`=`02 07` / 适马、三阳 `03 07` / 徕卡 `01 07`；
   段数 3 / 2 / 2 / 44；打包粒度上只有徕卡是"全系合包"，其余一镜一包。
4. **三阳与适马固件平台同源**：`0x16`、`0x18`（`e9 04`）、段数、EOH 位置逐项一致，
   型号 ID 落在相邻区间（`0x27801` vs `0x25003–0x26053`）。
4. 松下 17 支里，**8 支带完整 RTOS 符号**（`INITIAL_TSK / DATA_LATCH_TSK / TRANS_TSK /
   EXP1_TSK / EXP2_TSK / BLCOM_TSK / CMD_TSK / USER_TSK / OIS_TSK`），9 支被 strip。
5. **`EXP1_TSK` / `EXP2_TSK` 在全部带符号固件中一致存在** —— DFD 双曝光是端到端设计，
   不是某一支镜头的特例。这条对"连拍时 DFD 为什么跟不上"是关键证据。
6. 镜头 MCU 是 **ARM32 / Thumb-2**（`0x10038075`、`0x10061A6D` 均带 Thumb 位；
   全文件 `bx lr` 418 处、`push {..,lr}` 67 处，无一条 ARM64 `ret`）。
   **把机身 ARM64 的 AF 算法移植到镜头侧这条路不通**。
7. 机身 `/06_compress_pr` 明文里有 `lens_manager.c` + `lens_manager_thread.c` 常驻线程，
   以及 `lgn_plfupdate.c` 等 13 个 `lgn_*` 模块：镜头固件更新与镜头状态管理都在机身侧闭环。
8. 松下 `ctx+0x5F0`（连拍 fps 档位）取值集合实测为 **{0, 2, 5, 9, 30}**，全镜像无一处写 7；
   **机械 H + AFC 的 7 fps 是编排结果，不是可改常量**。改常量方案已放弃。
9. 索尼 E 卡口的"Lag-2 点单 + 结果过期外推 + tagged records 打包"三条调度哲学可借鉴，
   但电气层与帧格式**全部不可移植**。落到 S5M2 就是 L0 节拍源 / L1 指令流水 /
   L2 分区调度 / L3 仲裁 四层重写。
10. 官方历史固件**不可得**：松下只保留最新版，9 个旧版本号 POST 全部 302；archive.org 无二进制。
    版本差分只能靠厂商之间横向对比（本就是本仓库的主线）。

---

## 合法性

所有固件均为厂商公开发布的官方更新包，仅用于**互操作研究**（GPL/LGPL 反编译条款与
本地设备维修权范围内的分析）。仓库不提供任何刷写工具、不提供绕过签名校验的方法，
也不承担刷写风险。刷写请使用厂商官方流程。
