# 13 · 镜头—机身通讯层：总线、时钟、帧、周期

本篇回答"怎么通讯、什么频率、多少位、什么帧"。**能用证据回答的写死，不能的明确标注为候选。**

---

## 1. 结论速览

| 问题 | 结论 | 证据强度 |
|---|---|---|
| 物理总线 | **同步串行（SPI 从机）**为主，I2C 挂外设，UART 仅调试 | **强**（驱动文件 + 错误串） |
| 谁是主机 | **机身为 SPI 主机**，镜头为从机 | **强**（`SPI_Device with falling phase isn't implemented`） |
| 波特率 | **镜头侧固件里不存在**——SPI 从机的 SCK 由机身产生 | **强**（逻辑必然 + 无 BRR 初始化特征） |
| 镜头 MCU | 徕卡 = **TMPM343（Toshiba TX03，Cortex-M3，48 MHz）** | **强**（Jenkins 路径 + 驱动文件名） |
| 系统时钟 | **48 MHz**（常量 48 000 000 在固件内出现 13 次） | 中强 |
| 帧校验 | **有 CRC 字段、有长度校验** | **强**（`Packet Size Err %d`、`tCRC`、`2crc`） |
| 帧长度 | 未定位到常量，**不可断言** | 弱 |
| 控制周期 | 由 μT-Kernel 的 `CYC` 节拍 + 多任务驱动，非单一固定帧率 | **强**（`notes/10`） |
| 对焦抖动频率 | 松下 `IntFreq`=**14.4007**、`Foc_FreqActSet`、`AmpPrev` | **强**（字段表） |

---

## 2. 硬件层：徕卡固件把底牌全漏了

徕卡 `SLLens12.plf` 是**带调试符号的构建**，直接暴露了 Jenkins 源码路径与驱动清单：

```
D:\Jenkins\MAX-Prime-FW\release%2F18.3\src\Board\mcu\TMPM343\TX03_Periph_Driver\src\
    tmpm343_cg.c     ← Clock Generator（时钟/PLL/分频）
    tmpm343_tspi.c   ← TSPI = Toshiba SPI（主/从）
    tmpm343_uart.c   ← UART
    tmpm343_fuart.c  ← FIFO UART
    tmpm343_fc.c     ← Flash/Function Control
    tmpm343_mcd.c    ← Motor Control Driver
D:\Jenkins\MAX-Prime-FW\...\src\Board\mcu\TMPM343\TX03_I2C_Master.cpp
```

**⇒ 镜头板 = TMPM343（TX03 系列 M343）+ TSPI + UART/FUART + I2C Master + 电机驱动。**

外设地址聚类（全固件 4 字节对齐字面量统计，徕卡 7.2 MB）：

| 地址 | 命中 | 判断 |
|---|---|---|
| `0x40000000` | 88 | 外设区基址 |
| `0x400008F8` | 30 | 高位寄存器（中断/NVIC） |
| `0x40060000` | 26 | 疑似 TSPI/UART 组 |
| `0x40010000` | 23 | 疑似 TSPI 组 |
| `0x400C0000 / 0x400C0200 / 0x400C0400` | 7 / 7 / 7 | **CG 时钟发生器**（PLL、分频、时钟供给使能） |
| `0x20002000` | **1415** | 主数据区（linker 放在 SRAM 8 KB 之后） |

**外围芯片**（同一固件内命中）：

- `TCA6416` —— I2C 16 位 IO 扩展器（`TCA6416_I2CLockedException`）
- `ADP8861` —— LED 驱动，命令 `set <channel> <value_mA>` / `on` / `off`
- `PhotoInterrupter` / `PIBLEnable` —— 光电断续器（对焦原点/光圈限位）
- `PhaseA` / `PhaseB` + `ADValues: PhaseA=%i mV PhaseB=%i mV` —— **模拟双相位置检测**（不是增量编码器，是正弦模拟量采样）
- `InitWinding` / `winding current %i` / `MotorVoltage` / `TemperatureSensor`

---

## 3. 为什么"波特率"在固件里查不到

**因为镜头不是通讯的发起方。**

- 徕卡固件里 `SPI_Device with falling phase isn't implemented` 说明代码里有一个 **SPI Device（从机）模式**的实现分支，且只实现了某一相；
- `Error: SPI lock taken, bus is busy.` 说明有总线互斥；
- `Available SPI Commands are 'flashid'` —— **SPI 还被复用于读 Flash ID**（只在自检/升级时）；
- 没有任何 `BaudRate`、`SCK` 分频初始化证据，`BRR`/`SMR` 形态的串口初始化也没找到对应的常量写入。

SPI 从机的时钟永远由主机提供，从机只需在 SCK 边沿移位。**所以"波特率"这个参数在镜头侧根本不存在**，它由机身 L-mount 主控决定，只能实测。

UART 是另一回事（调试/日志口）：固件内出现的候选常量

| 常量 | 出现次数 |
|---|---|
| 19 200 | **18** |
| 38 400 | **16** |
| 1 000 000 | 9 |
| 57 600 | 4 |
| 14 400 000 | 4 |
| 460 800 | 3 |
| 115 200 | 2 |
| 9 600 / 921 600 / 8 000 000 | 各 1 |

19 200 / 38 400 的高重复说明它们以数组/多处引用形式存在，**最可能是调试串口波特率候选**，但无法排除是 ADC 判定阈值。**标注为候选，不写死。**

---

## 4. 帧层：有校验、有长度、有重试

| 证据 | 含义 |
|---|---|
| `Packet Size Err %d` | 收包时校验长度字段，不符则报错并丢弃 |
| `tCRC` / `2crc` / `b2crc0F` | 帧尾 CRC 字段（命名残留，非"crc"关键词误命中） |
| `F_Retry: %d` / `I_Retry: %d` | Focus / Iris 通道各自的重传计数 |
| `hwId expected %i <= %i value` / `hwRef expected %i <= %i value` | 帧内带硬件 ID 与参考值的一致性校验 |
| `ProtocolParser` + `ProtocolParser_Max_Impl.cpp` | 协议解析器独立成模块，按"命令 + 参数"解析 |
| `CommandPcbInt2Int3` | 命令从 Int2 转发到 Int3（两级中断上下文） |

**推断（标注为推断）**：帧 = `[命令码][长度][参数…][CRC]`，长度与 CRC 都由固件校验；
具体字段宽度与 CRC 多项式**未定位**，需要抓总线才能定。

---

## 5. 时间层：不是"一帧一周期"，而是多任务节拍

徕卡固件里的任务/同步对象全景（符号直接可读）：

- **任务**：`FocTsk`、`IrisTsk`、`BodyTsk`、`CmdTsk`、`DbgTsk`、`SubTsk`、`MrTsk`
- **中断标志**：`SCIFlg`（串口）、`SIOFlg`（同步串行）、`ADCFlg`、`FOCFlg`、`IRISFlg`、`CMDFlg`、`SYSFlg`、`SubFlg`、`MRFlg`
- **信号量**：`SysSem`、`MDSem`、`FocSem`、`IrisSem`、`I2CSem`、`ADSem`
- **互斥/邮箱**：`FocMtx`、`FocMbx`、`IrisMbx`、`CmdMbx`、`SubMbx`

**⇒ 通讯不是"发一帧—等一帧"的同步阻塞模式**，而是：`SCIFlg/SIOFlg` 中断置位 → 唤醒 `CmdTsk` → 投递 `CmdMbx` → 由 `FocTsk`/`IrisTsk` 分派执行。
这解释了为什么"提高连拍速度"不能靠"发快点"，而要靠减少 `CmdTsk` 的排队深度（见 `notes/12` 的 `CMD_DTQ`）。

同类机制在松下侧表现为 `TSK 72 / FLG 56 / DTQ 32 / CYC 21 / SEM 16`（`notes/10`），五家同一个 μT-Kernel。

---

## 6. 松下独有的"对焦抖动"参数组

松下非 strip 固件（7 支变焦）里有一张**调试字段表**，连续排列：

```
PN  Max0PF  Min0PN  Min0PF  WstOL  WstOL2  WstFL  WstFL2
Phase  Phase2  FocPos  Foc_FreqActSet
AmpPrev  IntFreq  DifAmpP  DifAmpS  DifFc1L  DifFc1H  DifFc2L  DifFc1H
AmpSubs  ObsGain  ChkGain  Result
```

这组名字的性质很明确：**振幅（Amp）、频率（Freq）、差分（Dif）、观测增益（ObsGain）、校验增益（ChkGain）、结果（Result）**。

- `WstOL` / `WstFL` —— worst open-loop / worst full-loop（最差开环/闭环值）
- `IntFreq` = 14.4007 —— 内部抖动频率（**不是通讯频率**，此前笔记里若被误读为通讯时钟，以本篇为准）
- `Foc_FreqActSet` —— 对焦抖动频率的实际设定值

**这条链路是松下 DFD 对焦的物理基础**：镜头持续做小振幅抖动，机身对比两帧相位差判定离焦方向。**抖动频率越高，单位时间内可判定的次数越多 ⇒ 合焦收敛更快**，但振幅下限受限于可分辨信噪比。这是"提高合焦率"最直接的抓手。

---

## 7. 想拿真数字，只能实测

| 目标 | 方法 | 采样要求 |
|---|---|---|
| SCK 频率 | 逻辑分析仪接镜头金手指的时钟/数据/片选三线 | ≥ 100 MS/s，才能看清 10 MHz 级边沿 |
| 帧长/帧间隔 | 同上，导出 SPI 从机解码（注意 CPOL/CPHA 极性） | 抓 ≥ 10 s 连续，覆盖"上电枚举—半按—AF—合焦—释放"全流程 |
| 帧率上限 | 统计连续帧的最短间隔 | 与 `CmdTsk` 队列深度对照 |
| UART 波特率 | 同时抓调试脚 | 依次试 19 200 / 38 400 / 115 200 |
| 抖动频率 | 抓马达驱动 PWM 脚 + 记录 `Foc_FreqActSet` 变化 | ≥ 1 MS/s |

**安全提示**：金手指是 10 针级细间距，探针短接会打穿机身供电，建议用转接板而非直接探针。

---

## 8. 未定项（不做断言）

1. 帧长与 CRC 多项式 —— 未定位常量。
2. SCK 实际频率 —— 由机身主控决定，固件无此参数。
3. 19 200 / 38 400 是否为调试串口波特率 —— 高重复但未证实。
4. 松下/适马/三阳/唯卓仕各自的 MCU —— 只有徕卡暴露了 TMPM343，其余为 strip 构建，未识别。
5. 机身侧主控型号与 L-mount 主控的 SPI 配置 —— 属机身固件范畴，不在本仓库。
