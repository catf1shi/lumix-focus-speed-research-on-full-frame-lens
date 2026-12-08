# 11 · 镜头与机身的通信参数（逐支）

本篇把“镜头对机身暴露了什么”系统化：身份字段、头部协议常量、能力/位置/驱动/校准四层参数，
并给出每一支的覆盖情况。数据：`data/lens_identity.csv`、`data/header_byte_matrix.csv`、
`data/param_matrix`（`panasonic_param_matrix.csv`）、`data/symbols_strict.csv`。

---

## 1. 身份层：机身认镜头靠三个字段

| 字段 | 位置 | 性质 |
|---|---|---|
| 型号 ID | `0x20–0x23`（大端） | 松下=型号码（如 `0x4013`=S-E100），适马=流水号（151555–155731），徕卡 `0x12008`，唯卓仕 169985 |
| 型号名字符串 | 定长 32 字节，位置随型号 | `LUMIX S 50/F1.4`、`AF 16/1.8 L`、`uAPO-SUMMICRON-SL 1:2/35 ASPH.` |
| 结构常量 | `0x18–0x19` | 松下 1001、适马 59403–59910、三阳 59652、徕卡/唯卓仕 59915 |

三者组合起来就是“镜头身份”。**机型固件做镜头识别，只可能看这三样**，不需要别的。

---

## 2. 头部 0x00–0x2F：哪些是协议常量，哪些随型号变

对同品牌全部固件逐字节投票（`utils`/`tools/comm_params.py`）：

| 品牌 | 样本 | 恒定字节 | 变化字节 |
|---|---|---|---|
| 松下 | 17 | **24** | 22 |
| 适马 | 61 | **20** | 23 |

松下恒定（协议骨架，17 支全同）：`0x00, 01, 02, 06–0D, 0F, 11–15, 1D–20, 22, 24, 28`
松下变化（身份/参数）：`0x03–05, 0E, 16–1C, 21, 25–27, 29–2F`

其中 `0x16–0x17` 是厂商字节（松下 `02 07`、适马 `03 07`、徕卡 `01 07`、唯卓仕 `06 07`），
`0x1E–0x1F` 是段数，`0x20–0x23` 是型号 ID。**顺序与含义已经能对上，可以按位置解析任何一支。**

---

## 3. 参数层：松下明文里有完整的参数命名体系

严格过滤（整串匹配标识符，排除随机可打印字节）后，松下测得 **140 个真实符号**，
徕卡 82、适马 21、三阳 16。松下这些符号按功能能分成八族：

| 族 | 代表符号（原文） | 含义 |
|---|---|---|
| POSITION | `FocPos12FocPos26FHP`、`FocPosDiv12to26`、`ZmPos256ZmPos511FocLDP`、`IrsMRPosIrsApNo` | 焦点/变焦/光圈马达位置的寄存器与换算 |
| DRIVE | `PulseNumPulseThr`、`RpDivNumstroke`、`OutwdPlsRetPls`、`OutwdVelRetVel`、`DrvActGrFeqID` | 脉冲数/阈值、行程细分、往返速度、驱动频率 ID |
| FILTER/GAIN | `P0_GainYP0_GainPP0_PhsY`（P0–P4 各一套）、`ShftValYShftValP`、`YawSlopeYawAD`、`ZmHysAD2` | 增益/相位/斜率/迟滞，P0–P4 对应多段或多次采样 |
| OIS | `GyroDCAjAdjSet`、`GyYawMaxGyYawMinGyPitMaxGyPitMinYawADAvePitADAve`、`ItunOIS_Gain_tbl`、`JtunOIS_Angle_tbl`、`OISAngleData`、`OISGainData` | 陀螺直流调整、偏航/俯仰限幅、增益表、角度表 |
| COMM_LINK | `DATA_LATCH_TSK`、`DATA_LATCH_DTQ`、`SPI_SUBFI_FLG`、`SEM_MS_SUBFI`、`SEM_MS_SUBO`、`LensDataRefM`、`PtucLD_LensDataRefM` | 数据锁存任务/队列、SPI 子接口标志与信号量、镜头数据参考模型 |
| PARAM_TABLE | `WtucAllAdjAdrs_tbl`、`AllAdjAdrsData`、`CtunTrk2Obj_tbl`、`tunLAF_Area_tbl`、`GtunImode2Step_tbl`、`HtucApvel2Imode_tbl`、`BFAdjBaseData`、`StucLd_DevelopStep` | 全部调整地址表、跟踪→目标表、**LAF 调参面积表**、Imode→步数表、BF 调整基准 |
| TRACKING | `AtnTracking`、`TrackingData`、`TrkDistance`、`TrkFStopper`、`BtnTrkFStopper`、`MoveModeI_TrkOff`、`PixPitchMovMode` | 追踪使能、追踪数据、追踪距离、行程挡块 |
| ERROR | `ErrABCntErrBACntFErrCyc`、`ErrorMSBErrorLSB`、`ReservedErr1MSB` | 双通道错误计数、错误周期、MSB/LSB 错误字 |

注意这些串是**相邻字段名被拼成一串**（如 `FocPos12FocPos26FHP` 实际是
`FocPos12` / `FocPos26` / `FHP` 三个字段名），说明原固件有一张按结构体字段顺序排列的调试/日志字符串表。

---

## 4. 最关键的一处机制：焦点位置是双分辨率

```
FocPos12FocPos26FHP        ← 12bit 与 26bit 两种焦点位置 + FHP 标志
FocPosDiv12to26            ← 12→26 换算函数
ZmPos256ZmPos511FocLDP     ← 变焦位置 256/511 刻度 + FocLDP
```

这说明机身↔镜头的焦点位置至少有两套刻度：**12 bit 粗刻度**（机身 AF 算法的常用单位）
与 **26 bit 细刻度**（镜头侧马达细分）。两者之间由 `FocPosDiv12to26` 换算。

对合焦率的含义很直接：机身在 12 bit 空间里判断“到位了”，落到镜头侧 26 bit 空间其实还有
`2^14` 级细分余量 —— **合焦判据的量化误差来自这一层换算**，不是算法本身不准。

---

## 5. 逐支覆盖：完整参数体系只出现在 7 支变焦里

`data/panasonic_param_matrix.csv`（数字为该族命中符号数）：

| 型号 | POSITION | DRIVE | FILTER/GAIN | OIS | COMM_LINK | PARAM_TABLE | TRACKING | ERROR |
|---|---|---|---|---|---|---|---|---|
| S-E2470 | 8 | 18 | 19 | 16 | 8 | 15 | 9 | 3 |
| S-E70200 | 8 | 18 | 22 | 18 | 8 | 15 | 9 | 3 |
| S-R1635 | 8 | 18 | 19 | 16 | 8 | 15 | 9 | 3 |
| S-R24105 | 8 | 18 | 20 | 17 | 8 | 14 | 9 | 3 |
| S-R28200 | 8 | 18 | 21 | 18 | 8 | 15 | 9 | 3 |
| S-R70200 | 8 | 18 | 20 | 18 | 8 | 14 | 9 | 3 |
| S-R70300 | 8 | 18 | 21 | 18 | 8 | 15 | 9 | 3 |
| S-X50 | 0 | 0 | 0 | 0 | 6 | 0 | 0 | 0 |
| 其余 9 支（定焦+E100+R2060+R1428+R1840） | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

**重要限定：符号缺失 ≠ 功能缺失。** 这 9 支是编译时剥掉符号表的构建（同品牌、同容器、
同内核，只是没带调试串）。所以上表只能读成“哪几支的固件里能看见参数名”，
不能读成“哪几支镜头没有 OIS 或追踪”。

能把功能差异坐实的，是另外两个独立证据：
- **OIS 实物特征**：7 支变焦全部带 OIS（S-R1635/E2470/E70200/R70200/R24105/R28200/R70300），
  定焦里 S-X50、S-S18/24/35/50/85、S-E100 确实无防抖 —— 与符号覆盖完全吻合。
- **文件体积/代码占比**：见 `notes/08`。

---

## 6. 其他厂商的通信证据

| 品牌 | 串（原文） | 说明 |
|---|---|---|
| 徕卡 | `SPI_Device with falling phase isn't implemented`<br>`Available SPI Commands are 'flashid'`<br>`Error: SPI lock taken, bus is busy.`<br>`21TX03_SPI_Master_error` | 徕卡镜头侧是 **SPI 从机**，有总线锁；`21TX03` 是主控型号 |
| 徕卡 | `I2C` 出现 3 次 | 另有 I²C 通道（传感器/EEPROM） |
| 三阳 | `FW Update CMD , Final Address %x , %x , Size : %d !!` | 固件更新命令的报文格式（地址+长度） |
| 适马 | 严格过滤后仅 21 个标识符，无 BLCOM/DTQ/TSK 类符号 | 通信层符号被剥离，只能看结构 |
| 唯卓仕 | 明文只有容器头 + `AF 16/1.8 L` + 时间戳 | 全密文，通信层不可见 |

---

## 7. 结论：通信参数的四层模型

```
第 1 层 身份    : 型号ID(0x20-0x23) + 型号名(32字节) + 结构常量(0x18-0x19)
第 2 层 能力    : OIS 有无、AF 有无、段结构、尺寸档
第 3 层 位置/驱动: FocPos12/26、ZmPos256/511、IrsMRPos、PulseNum/Thr、RpDivNum、OutwdVel
第 4 层 校准表  : tunLAF_Area_tbl、tunOIS_Gain_tbl、tunOIS_Angle_tbl、AllAdjAdrs_tbl、CtunTrk2Obj_tbl
```

- 第 1 层已完全解析，可以逐支列出（`data/lens_identity.csv`）。
- 第 3 层只在 7 支变焦里看得见名称，数值要靠反汇编取寄存器初值。
- 第 4 层是**真正影响对焦速度与合焦率的调参面**：面积表决定 AF 搜索窗口，
  增益/角度表决定 OIS 补偿响应，跟踪表决定追焦预测。

---

## 8. 下一步（可执行）

1. 把 `tunLAF_Area_tbl` / `CtunTrk2Obj_tbl` 定位到文件偏移（在符号串附近的 ARM literal 引用里找），
   取出表内容 → 得到每支镜头的 AF 搜索窗口与追踪参数实际值。
2. 用 `FocPosDiv12to26` 的函数体反汇编，确认 12↔26 换算的舍入方式。
3. 对 7 支变焦做参数表区间对比（不同焦距的 `WtucAllAdjAdrs_tbl` 地址表差异）。
