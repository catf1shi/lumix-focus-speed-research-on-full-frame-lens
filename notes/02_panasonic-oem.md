# 02 · Panasonic 原厂 L 卡口全系（17 支 / V2.0）

## 1. 获取方式（可复跑）

列表页 `https://av.jpn.support.panasonic.com/support/global/cs/dsc/download/index5.html`，
每支镜头详情页 `.../download/ff/dl/<model>_dl.html` 内含表单：

```
POST https://av.jpn.support.panasonic.com/support/cgi-bin/global_cs/dsc/download_lmount.cgi
MODEL=S-<型号>V<三位版本>.zip
submit=Accepted
```

注意 CGI 路径必须带 `/support/cgi-bin/...`（漏掉 `bin` 会 404）。返回 zip 内只有 1 个 `.plf`。

## 2. 清单

| 型号 | 段数 | 带 RTOS 符号 | 备注 |
|---|---|---|---|
| S-R1428 / S-R1635 / S-R1840 / S-R2060 | 3 | 否 | 变焦，strip |
| S-E2470 / S-E70200 | 3 | 是 | 恒定 f/2.8 |
| S-R24105 / S-R28200 / S-R70200 / S-R70300 | 3 | 是 | R70300 版本字段异常（0x102） |
| S-S18 / S-S24 / S-S35 / S-S50 / S-S85 / S-X50 / S-E100 | 3 | S-X50、S-E100 是；其余否 | 定焦 |

8 支带符号：`S-X50 / S-R1635 / S-E2470 / S-E70200 / S-R24105 / S-R28200 / S-R70200 / S-R70300`。

## 3. 带符号 8 支的任务集（完全一致）

```
TSK(9): INITIAL_TSK  DATA_LATCH_TSK  TRANS_TSK  EXP1_TSK  EXP2_TSK
        BLCOM_TSK  CMD_TSK  USER_TSK  OIS_TSK
SEM(2): SEM_MS_SUBFI  SEM_MS_SUBO
DTQ(4): BLCOM_DTQ  CMD_DTQ  OIS_DTQ  DATA_LATCH_DTQ
FLG(7): USER_FLG  UART_FLG  OIS_FLG  EXP1_FLG  EXP2_FLG  TRANS_FLG  SPI_SUBFI_FLG
CYC(2): USER_CYC  OIS_CYC
```

跨 260 KB–875 KB、跨定焦/变焦/微距全部一致 → 这是松下镜头 MCU 的**统一固件骨架**。

- `BLCOM_*`（BLuetooth COMmunication）→ 镜头侧本身带蓝牙任务，与 S5M2X 的蓝牙配对链路相关。
- `EXP1_TSK` / `EXP2_TSK` 双曝光任务独立成线程 → DFD 的两帧由镜头自身节拍产生，
  不由机身逐帧触发。这解释了为什么 DFD 与连拍冲突：镜头要"做完两帧才算出 PSF 差"。

## 4. 身份锚点

17 支末段都内置 32 字节定长型号名，格式 `LUMIX S <焦距>/<光圈>`，不足补空格，
后跟 1 字节类别标记（`M`/`E`/`A`）。例：

```
S-X50   0x3AF3D  "LUMIX S 50/F1.4"
S-E100  0x4824E  "LUMIX S 100/F2.8 MACRO"
S-R2060 0x4822E  "LUMIX S 20-60/F3.5-5.6"
S-S50   0x4342E  "LUMIX S 50/F1.8"
```

这是现成的"固件 ↔ 实物镜头"身份校验位，改固件时必须原样保留，否则机身可能拒绝识别。

## 5. 历史固件不可得（已实证）

松下官方只保留最新版。9 个旧版本号 POST 全部返回 **302**：

`S-R2060V011/V010、S-X50V011、S-S50V010、S-E2470V011、S-R24105V010、S-R70300V011、S-S85V010、S-R1635V010`

archive.org CDX 对 `r2060*` 只有 2 条页面快照（2025-08-11、2025-10-23），无二进制。
**结论：做版本差分只能靠厂商横向对比**，即本仓库第 03 节与适马/徕卡的对照。

## 6. 固件 ↔ 机身的分工

机身 `/06_compress_pr` 明文（36,029,824 B，`BASE = 0x11CA4C264`）里有：

- `lgn_plfupdate.c`（VA `0x11E8590D0`）—— `.plf` 解析与刷写
- `lens_manager.c` / `lens_manager_thread.c` —— 常驻镜头管理线程
- `evm_lens.c`、`af_pd_lens_drive.c`、`af_electronic_burst.c`

即：**镜头固件的解析、更新、状态轮询、对焦指令下发全在机身侧闭环**，
镜头只负责执行与上报。这决定了改造重心只能在机身侧（L1/L2 层）。
