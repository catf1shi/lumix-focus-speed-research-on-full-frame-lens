# 17 · 对焦时序 · 协同防抖 · 原厂标定（完整链路）

本篇把前面 13/14 的碎片拼成一条完整链路，并**修正一处此前的错误结论**。

---

## 0. 修正：徕卡对焦用 VCM，不是步进

徕卡固件 0x49C60 区域的字符串序列给出了直接证据：

```
configure vcm default            ← VCM 音圈马达
Setting power to %i %%           ← 按功率百分比驱动（VCM 特性，不是步进）
Motor Voltage Error              ← 电压异常保护
Closed Loop disabled             ← 闭环可被关闭
Encoder Position is %i
Current Position: %i
H-Bridge turned Off
PhotoInterrupter ... off
```

**结论修正**：
- 徕卡**对焦 = VCM 音圈马达 + 功率百分比驱动 + 电压保护**；
- 徕卡**光圈 = 步机**（`Aperture_Stepper_Impl.cpp`，两套独立机构）；
- `notes/14` 里把徕卡整体写成"步进 + H 桥"不准确，以本篇为准。

另有一个关键的寻址机制：

```
getBlockOfValuesAtIndex     ← 参数按"块 + 索引"访问
```

这是"静态地址表找不到"的正解：**参数不是集中数组，而是块结构 + index 偏移**。

---

## 1. 一次对焦：相机与镜头各干什么

### 1.1 完整时序

| 阶段 | 相机侧 | 镜头侧 |
|---|---|---|
| ① 半按 | 采样对比度/相位，算离焦量与方向 | 待机，`CmdTsk` 监听 |
| ② 下发 | 打包：目标位置 + 速度 + 驱动模式 | `CmdTsk` 收帧 → 校验（长度/CRC/hwId）→ 投递 `CmdMbx` |
| ③ 决策 | — | `FocTsk` 取消息 → 选 `DrvActGr`（动作组）→ 绑定 `FeqID` |
| ④ 执行 | — | 大步跳（松下 `FocJmp` / 徕卡 `Ramp` 斜坡）→ 末段闭环 |
| ⑤ 反馈 | 收 `DrivingStatus` | 每周期上报：`pos / target / speed / diff / tol / dsg / stable` |
| ⑥ 判决 | 看到 `stable` 或 `sgFinished` → 合焦完成 | 或 `timeoutMs` 耗尽 → `isTimeout` 上报失败 |
| ⑦ 微调 | 若未合焦，按新离焦量再下发 | 重复 ②–⑤ |

### 1.2 镜头侧的两套对焦哲学

**松下（DFD，抖动相位）**：

```
下发 TrgtPos → FocJmp 大步跳 → M_Wob 抖动
      ↓
抖动参数：Amp / Num / FeqID / AmpShift / PhShift
      ↓
观测：Max0PN/PF（峰值）、WstOL/WstFL（最差开/闭环）、DifAmpP/S、DifFc、DifXi、DifHiA
      ↓
增益：ObsGain（观测）、ChkGain（校验）→ Result
```

**松下把"离焦方向判定"放在镜头里做**：镜头自己抖动、自己测峰、自己算相位。
相机只给目标位置与模式。这是松下 DFD 的核心——**镜头是有"判断力"的**。

**徕卡（VCM 位置闭环）**：

```
下发给 VCM：position + speed（命令必须两者同时给："Please provide <position> && <speed>"）
      ↓
Ramp 斜坡加速 → 定位 → 闭环
      ↓
判据：diff <= tol 且 stableCounter 达标 → 完成
      ↓
失败路径：timeoutMs 耗尽 → isTimeout
```

**徕卡把"判断"放在相机**：镜头只负责"走到位置并报告稳定"，`tol` 与 `stableCounter` 是判定门槛。

**这一差别直接决定优化策略**：
- 松下要改**镜头内部的抖动与观测参数**；
- 徕卡只需改**容差与稳定帧数**（在镜头侧就能改，因为判据在镜头里执行）。

---

## 2. 协同防抖：两种架构在"干什么"

### 2.1 松下：镜头陀螺闭环 + 机身 IBIS，双系统

镜头侧 OIS 是**独立完整闭环**（`notes/14` 的字段序列）：

```
GyrADYaw / GyrADPit           陀螺原始 AD
   ↓ OffsetP / OffsetY（零点偏移）
   ↓ BCurrent（偏置电流）
   ↓ HAGainP / HAGainY（手抖增益）
   ↓ CnvGainP / CnvGainY（AD→角速度换算）
   ↓ WidthPit / WidthYaw（行程宽度）
   ↓ PosPit1-2 / PosYaw1-2（中位标定）
   ↓ YawDrv1..4 / PitDrv1..4（四段驱动增益）
   ↓ YawThreH / YawThreL（双阈值）
   ↓ Status
```

**这意味着镜头自己能防抖，不需要相机告诉它抖了多少。**
协同点只有两个：
1. **分工**：谁补偿多少（机身五轴 vs 镜头两轴）；
2. **不打架**：镜头 OIS 的行程用尽时要让位给机身。

### 2.2 徕卡：镜头零防抖，机身全责

`Gyro` / `OIS` 在徕卡固件中命中 **0**。镜头只提供两个量给机身：
- **焦距**（决定补偿角度换算）
- **对焦距离**（微距时影响补偿量）

**协同点只有一个：数据供给**，没有任何闭环交互。这也意味着**徕卡型镜头不可能通过改镜头固件来改善防抖**。

---

## 3. 通信：帧与周期（摘要，详见 notes/13）

| 项 | 值 |
|---|---|
| 物理层 | SPI 从机（镜头），SCK 由机身产生 |
| 帧 | `[命令码][长度][参数][CRC]`，有 `Packet Size Err` 校验 |
| 校验 | CRC 字段 + `hwId expected <= value` |
| 通道 | `CmdMbx`（命令）、`FocMbx`（对焦）、`IrisMbx`（光圈）、`SubMbx` |
| 任务 | `CmdTsk` 收、`FocTsk` 执行、`IrisTsk` 光圈、`BodyTsk` 机身侧、`MrTsk` 电机 |
| 周期 | μT-Kernel `CYC` 节拍驱动，不是固定帧率 |
| 状态上报 | `DrivingStatus` 每周期，字段见 1.1 |

---

## 4. 原厂标定：两家各标什么

### 4.1 徕卡（有完整流程串，可直接还原）

```
InitMrDriveCalibsiteToPi            ← MR 驱动标定到 PI（光电断续器）
drive from calibration side -> check PI
drive from opposite side     -> check PI
stopper found -> move deformed value
move deformed value timeout  -> ERROR
ofa: Missing Offset / ofb: Missing Offset    ← A/B 相零点偏移
Encoder reset                        ← 编码器清零
Programmed First Data                ← 首次数据写入
Manufacturer ID is %i                ← 器件 ID 校验
```

光圈侧：

```
Aperture Init: Failed check for ApertureOpen
Aperture Init: Failed check for ApertureClosed
Aperture Init: Time out for DriveToOpenPosition
```

**流程本质**：找到 PI 原点 → 双向逼近验证 → 记录两端极限 → 写 A/B 相偏移 → 写编码器零点。
标定缺失会导致 `Missing Offset`，闭环直接不可用。

### 4.2 松下（Chk 单元清单）

`notes/14` 已列，共 8 个出厂检查单元：

| 单元 | 标定对象 |
|---|---|
| `ChkPos` | 变焦/对焦/光圈位置（`ZomAD` 三档、`ZmPos32/256/511`、`FMtrPos`、`FHysPos`） |
| `ChkZomAD` | 变焦 AD（`RwADMax/Min`、`FiADMax/Min` ×3 档） |
| `ChkGyro` | 陀螺双轴 AD |
| `ChkOISAj` | OIS 调整（增益/宽度/位置/偏置） |
| `ChkOISTY` | OIS 类型与四段驱动、双阈值 |
| `ChkMFRng` | 马达力矩范围与短路检测（`PulseNum/PulseThr`） |
| `ChkSw` | 开关状态（`SwStatO/L/A/F/P`、`TcStat`） |
| `TConChk` | 温度/温控 |

**松下的标定粒度明显更细**：每个单元都有 `Result / Status`，且 AD 校准分三档（对应变焦的三个区段）。

---

## 5. 性能监控：徕卡自带 MCU 占用率统计

```
MCU maximum usage %i
MCU average usage %i
getUsageTimerOverflow
```

**这是改固件时最有用的自检指标**：任何"提高对焦速度"的改动，都可以用它验证是否把 MCU 打满。
如果 `getUsageTimerOverflow` 触发，说明周期已溢出，此时提速反而会导致丢帧、AF 抖动。

---

## 6. 提速落点（基于本篇的确定结论）

| 目标 | 松下 | 徕卡 |
|---|---|---|
| 加快粗定位 | `FocJmp` 跳跃步加大 | `Ramp` 斜率加大（speed 提高） |
| 加快末段收敛 | `ObsGain` ↑ | `tol` 放宽 + `stableCounter` ↓ |
| 提高抖动判定率 | `Foc_FreqActSet` / `IntFreq` ↑ | 不适用（无抖动） |
| 减少往复 | `FHysPos` / `HysDir` 收窄 | `tol` 与 `diff` 的判定关系 |
| 保险手段 | 无（未见监控串） | **`MCU maximum/average usage` 自检** |

---

## 7. 仍未解决

1. 松下 PLF 分段加载基址 —— 未定，导致松下无法做跨函数追踪。
2. 徕卡日志字符串不走直接字面量引用（1.52 M 指令只 573 处命中，关键串几乎全不在），说明走 `getBlockOfValuesAtIndex` 的块表，块表位置未定位。
3. `tol` / `stableCounter` / `speed` 的**具体数值**仍未取到——只能确认它们是可设参数，不是硬编码。
4. 松下的 `DrvActGr` 动作组表内容未取到。
