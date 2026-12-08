# 14 · 马达驱动 / 光圈 / 防抖协同：三层参数模型

本篇回答四件事：**马达怎么驱动、推速由哪些参数决定、光圈怎么控、防抖怎么协同**。
字段名与结构来自松下固件的完整调试字段序列（`data/panasonic_field_sequence.csv`，890 条）
与徕卡的源码路径 + 运行时日志格式串。**数值除特别标注外均未取到可信值。**

---

## 1. 核心发现：镜头驱动是三层结构

松下把"命令 → 动作组 → 电机"分成三层，字段表里能直接读出：

```
【命令层】 TrgtPos / DrvVel / DrvMode / MoveMode / DbgMode / FeqID
              ↓
【动作组】 DrvActGr / DrvActGrFeqID        ← 频率组编号，决定这一动作走哪套时序
              ↓
【电机层】 MtrMode / Current / PulseNum / PulseThr / Vel2x16
              ↓
【反馈层】 NowPos / FocPos26 / FMtrPos / FMRPos / FHysPos / Phase / PICnt
```

**含义**：一次对焦命令不是"给出目标位置就通电"，而是先选**动作组（DrvActGr）**，
动作组绑定**频率组（FeqID）**，再按速度（DrvVel / Vel2x16）执行。
所以"让对焦更快"必须**三层一起改**，只改速度会被动作组的时序卡住。

---

## 2. 对焦马达：松下走"位置闭环"，徕卡走"电流闭环"

### 2.1 松下（S-E2470 字段序列原文）

```
FocDrv 单元：NowPos · FocDrv · Dist5mm · OfstMode · HysDir · FeqID · MoveMode
            · TrgtPos · ZmPosAD · ZmPos256 · ZmMinPls · ZmPosAD2 · ZmPosTrk
            · FocJmp · DrvVel · DrvMode · DrvActGrFeqID · I_TrkOff · Current · Result
```

- `FocJmp` —— **跳跃步**：远距离调焦时先大步跳，跳完再闭环微调。这是"对焦快"的第一功臣。
- `DrvVel` —— 驱动速度（与光圈侧 `Vel2x16` 同族，但这里是单一值）。
- `Dist5mm` —— 距离标尺（5 mm 量纲），用于把"物距"映射为焦程比例。
- `HysDir` / `OfstMode` —— 磁滞方向与偏移模式，**决定往复调焦时不来回抖**。
- `ZmPosTrk` / `ZmMinPls` —— 变焦位置追踪与最小脉冲（变焦联动时的补偿基准）。
- 反馈：`NowPos` → `FocPos26`；马达实位 `FMtrPos`、参考位 `FMRPos`，`FHysPos` 为磁滞带。

**⇒ 松下的对焦速度 = 步长（FocJmp）+ 速度（DrvVel）+ 频率组（DrvActGrFeqID）+ 抖动频率（Foc_FreqActSet）四者耦合。**

### 2.2 徕卡（源码路径与日志原文）

```
Application/Focus/FocusUnit/FocusUnitDouble_Impl.cpp     ← 双对焦单元
Application/Focus/FocusElement/FocusInit/FocusInit_Closedloop.cpp
Board/Driver/BUYD/ClosedloopInitializationSequence_Impl.cpp
Application/Ramp/Ramp_Impl.cpp                            ← 速度斜坡
```

运行时状态机（日志格式串）：

```
start -> PREPARE
DrivingStatus %d isDriving %d isNotDriving %d isTimeout %d
             pos %d dsg %d target %d speed %u diff %d tol %u
Driving timeout %i ms - pos %i target %i stable %i timeover %i dsg %i
sgFinished %d notStable %d timeoutEnabled %d timeoutOver %d
           timeoutMs %u timeoutRest %u stableCounter %d nextFrameDone %d
```

**这行日志把闭环判据全写出来了**：`pos`（当前位置）、`target`（目标）、`speed`、
`diff`（差值）、`tol`（容差）、`dsg`（designated/设计步数）、`stable`（稳定标志）、
`timeoutMs`/`timeoutRest`（超时剩余）。**dar = 用 `diff <= tol` 且 `stableCounter` 达标判"到位"，超时则报错。**

驱动硬件：

- `H-Bridge turned On/Off` —— H 桥直接驱动，**没有细分驱动器**
- `MotorVoltage`、`Power is %i %%` —— 占空比式电压控制
- `AD Value ch1 %i` / `AD Value ch2 %i` —— **双相电流采样**（闭环依据）
- `ReadChannel1/2`、`InitWinding`、`winding current %i` —— 绕线初始化
- `PhotoInterrupter on/off`、`PI Value: %i`、`Encoder reset` —— 原点基准与计数清零
- `ofa: Missing Offset` / `ofb: Missing Offset` —— **A/B 相零点偏移必须标定，缺失则无法闭环**

标定流程（出厂）：

```
InitMrDriveCalibsiteToPi        ← MR 驱动标定到 PI（光电断续器）
drive from calibration side -> check PI
drive from opposite side     -> check PI
stopper found -> move deformed value
move deformed value timeout  -> ERROR
```

### 2.3 两家对比

| 维度 | 松下 | 徕卡 |
|---|---|---|
| 位置反馈 | 数字位置 12/26 bit + 马达实位 | 模拟双相（`PhaseA/B mV`）+ PI 原点半圈 |
| 电流反馈 | 未见（`Current` 字段在命令层） | **双相 AD 采样（ch1/ch2）** |
| 驱动 | 动作组 + 频率组 + 步数 | H 桥 + 占空比 + Ramp 斜坡 |
| 到位判据 | 位置差 + 磁滞带 | `diff <= tol` + `stableCounter` |
| 大步快移 | `FocJmp` 跳跃步 | `Ramp` 斜坡，无跳跃概念 |

---

## 3. 光圈控制：两家都是步进，但参数暴露程度差很多

### 松下（字段序列原文）

```
Iris 单元：FocPos · PICnt · IrsJmp · TrgtPos · Vel2x16 · DrvMode · DbgMode
          · MtrMode · Current · MoveMode · FeqID · Result · IrsPos
          · ReRstLnsActSet · DrvActGr
```

配套换算与标定项（`notes/12` 的 19 项里）：

| 项 | 作用 |
|---|---|
| `Vel2x16` / `IrsSetCrVel2x16` | 光圈速度，**2×16 bit 定点**（整数部分+小数部分） |
| `IrsJmp` | 光圈跳步（大光圈↔小光圈切换的快跳） |
| `MtrMode` | 马达模式（可能对应微步/全步） |
| `Current` / `MtrMode` | 保持电流与驱动电流分开设定 |
| `PICnt` | 光电断续器计数（光圈开合的物理限位） |
| `IrsAv2ApNo` | 光圈值（Av）→ Ap No 编号换算 |
| `IrsRngAjActSet` | 光圈范围调整设定（出厂标定） |
| `IrsStopNGApNo` | 停止判定 NG 的光圈号（故障码） |
| `IrsDrvStep` | 驱动步数 |
| `tucOpenSapNo_Data` / `tucCloseSapNo_Data` | 开/关两个方向的光圈标定数据 |

**⇒ 光圈速度天然是"去程/回程两套"**（Open/Close 各一份标定），
这与对焦的 `OutwdPlsRetPls` / `OutwdVelRetVel`（去程/回程脉冲、去程/回程速度）完全同构。

### 徕卡

```
Application/Aperture/Aperture_Stepper_Impl.cpp
Application/Aperture/Aperture_Init.cpp
Err_Aperture_Stepper Ramp null pointer
Aperture Init: Failed check for ApertureOpen / ApertureClosed
Aperture Init: Time out for DriveToOpenPosition
```

徕卡光圈 = 步进 + **Ramp 斜坡**（与对焦共用 `Ramp_Impl`），
初始化必须实测"全开/全闭"两个极限，超时即失败。
命令接口 `Please provide <position> && <speed>` —— **位置与速度必须同时给**，与松下三层结构对应。

---

## 4. 防抖协同：两种完全不同的架构

### 4.1 松下 = 镜头侧 OIS + 机身 IBIS 双系统

镜头侧有**完整陀螺闭环**（字段序列原文）：

```
ChkGyro   → GyrADYaw · GyrADPit                     ← 双轴陀螺原始 AD
ChkOISAj  → OffsetP · OffsetY · BCurrent
            HAGainP · HAGainY · CnvGainP · CnvGainY
            WidthPit · WidthYaw · PosPit1 · PosPit2
            PosYaw1 · PosYaw2                      ← 手抖增益 / 换算增益 / 行程宽度 / 位置
ChkOISTY  → TYmode · YawOfst · Status
            YawDrv1 · YawDrv2 · YawDrv3 · YawDrv4
            PitDrv1 · PitDrv2 · PitDrv3 · PitDrv4  ← 四段驱动（偏航 4 / 俯仰 4）
            YawThreH · YawThreL                     ← 阈值高/低
```

配套调参表（`notes/11` 的 OIS 族）：
`ItunOIS_Gain_tbl`、`JtunOIS_Angle_tbl`、`tunOIS_Angle_tbl_Mov`、`OISAngleData`、`OISGainData`、
`GyroDCAjAdjSet`、`YawSlope`、`YawAD`、`ZmHysAD2`。

以及所有固件都有的那两个调试表头：
`Freq[Hz]PosA_YawPosA_Pit`（陀螺采样频率与双轴位置）、`IntFreq`。

**⇒ 松下镜头的 OIS 是"四段分段线性化 + 双轴独立阈值 + 行程宽度标定"**，
`YawDrv1..4` / `PitDrv1..4` 说明大角度与小角度用不同驱动增益——这是抑制大抖与细抖兼顾的典型做法。

### 4.2 徕卡 = 镜头无防抖，全靠机身 IBIS

对徕卡 `SLLens12.plf` 全文件搜 `Gyro`、`OIS`、`Stab`：

| 关键词 | 命中 |
|---|---|
| `Gyro` | **0** |
| `OIS` | **0** |
| `Stab` | 1（仅在 `notStable` 状态字符串里，指"未稳定"，与防抖无关） |

**结论：这支 SL 镜头里没有任何光轴防抖实现**，防抖 100% 由机身 IBIS 承担。
镜头通过通讯只提供机身 IBIS 需要的两个量：**焦距**与**对焦距离**（后者影响微距时的补偿量）。

### 4.3 协同模型结论

| 架构 | 谁做防抖 | 机身需要镜头什么 |
|---|---|---|
| 松下型（镜头 OIS + 机身） | 双系统并行，需避免互相打架 | 镜头 OIS 的状态与行程标定；机身提供抖动信息 |
| 徕卡型（纯机身 IBIS） | 仅机身五轴 | 焦距、对焦距离（微距修正） |

**这解释了为什么松下镜头固件里有 12 个 OIS 参数项，而适马/徕卡系镜头一个都没有。**

---

## 5. 能提高对焦速度的参数（按收益排序）

| 序 | 参数 | 机理 | 副作用 |
|---|---|---|---|
| 1 | `DrvVel` / `Vel2x16` / 徕卡 `speed` | 直接决定单位时间走多少步 | 过冲、啸叫、末段画质抖动 |
| 2 | `FocJmp` / `IrsJmp` | 大步快跳缩掉粗定位时间 | 跳过头要反向回补，反而更慢 |
| 3 | `DrvActGrFeqID` / `DrvActGr` | 换更高频动作组，缩短每步周期 | 电流上升、发热、力矩余量下降 |
| 4 | `Foc_FreqActSet` / `IntFreq` / `DifFc` | DFD 抖动频率↑ → 单位时间可判定相位差次数↑ | 振幅下限受信噪比约束，太高测不到 |
| 5 | `Amp` / `AmpShift` / `PhShift` | 抖动振幅/相位可切，短行程用小振幅防过冲 | 大振幅拖慢收敛 |
| 6 | `ObsGain` / `ChkGain` | 观测增益↑ → 闭环收敛代数↓ | 增益过高振荡 |
| 7 | `Max0PN/0PF`、`WstOL/WstFL` | 是"最坏值"记录，改它等于改限幅 | 削弱保护，可能撞限位 |
| 8 | `PulseNum` / `PulseThr` | 脉冲阈值决定起步与停止的判定灵敏度 | 太小会误判到位 |
| 9 | 徕卡 `tol` / `stableCounter` | 容差放宽 + 稳定帧数减少 → 更快判到位 | 合焦精度下降（这正是"合焦率"的权衡点） |
| 10 | `HysDir` / `OfstMode` / `FHysPos` | 磁滞带收窄 → 往复次数减少 | 太窄会在焦点附近反复 |

**关键权衡**：第 9 条是唯一的"软件层面免费加速"——不改机械就能让机身更早认为已合焦。
代价是合焦率（严格说是精度）下降，而对焦速度提升。这正是用户此前提到的"重构连拍/AF/合焦率逻辑"的落点。

---

## 6. 数值可信度（必须说清）

- **字段名、结构序列、参数族：可靠**。来自固件内字符串表的原样提取（`data/panasonic_field_sequence.csv`）。
- **数值：绝大多数不可信**。`param_values.csv` 里的浮点值存在类型误读（把 uint16/指针当 float），
  典型如 `DrvMode = 15.4029`、`prpz = -30720`（即 0xFFFF8800 之类）—— 这些**不是真实参数值**。
- 唯一可交叉验证的数值：`IntFreq = 14.4007`（7 支变焦完全一致）、系统时钟 `48 MHz`。
- 真正取到数值的唯一办法：反汇编 `WtucAllAdjAdrs_tbl` 的读取代码拿实际偏移，或在线读 RAM。

---

## 7. 未定项

1. `DrvVel` / `Vel2x16` 的物理单位（步/秒？脉冲/ms？）—— 未定位换算代码。
2. `Dist5mm` 的量纲语义（5 mm 一步？还是 5 mm 处？）—— 未确认。
3. `YawDrv1..4` 的分段边界值 —— 未取到。
4. 徕卡 `Ramp` 的加速度曲线形式（梯形？S 型？）—— 只有源码路径，无参数。
5. 松下 OIS 与机身 IBIS 是否共享同一陀螺数据 —— 需要抓总线才能确认。

---

## 8. 修正（2026-12-09）

后续在徕卡固件 0x49C60 区域取到 `configure vcm default`、`Setting power to %i %%`、`Motor Voltage Error`、`Closed Loop disabled`，
证明**徕卡对焦机构是 VCM 音圈马达（按功率百分比驱动），不是步进**。
本笔记第 2.2 节把徕卡整体描述为"H 桥 + 步进"不准确：**对焦=VCM，光圈=步进**。
另发现参数访问走 `getBlockOfValuesAtIndex`（块 + 索引），不是静态地址表。详见 `notes/17`。
