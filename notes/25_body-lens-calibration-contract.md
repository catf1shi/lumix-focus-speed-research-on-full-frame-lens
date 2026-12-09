# 25 · 原厂镜头标定：机身向镜头索取的 20 项数据

> 机身固件 `0x01E04381–0x01E04661` 是一整块 `[ASSERT]` 串区，逐个列出机身从镜头读取的标定数据表。
> **这就是"原厂镜头标定"的全部清单，也是镜头固件里那些大块参数表的用途。**

---

## 1. 完整 20 项

| # | 读取函数 | 数据 | 对焦相关度 |
|---|---|---|---|
| 1 | `vReadAvData` | 光圈（Av）数据 | 中 |
| 2 | `vReadChiefRayData4SaEoAdaptor` | 主光线（适马 EO 适配） | 高 |
| 3 | `vReadDFDLensData` | DFD 镜头数据 | **极高** |
| 4 | `vReadDefocusData` | 离焦量数据 | **极高** |
| 5 | `vReadDistortionData` | 畸变 | 低 |
| 6 | `vReadDistortionData4SaEoAdaptor` | 畸变（适马 EO） | 低 |
| 7 | `vReadExFocusMagData` | 扩展对焦倍率 | 高 |
| 8 | `vReadExFocusSpdData` | **扩展对焦速度** | **极高** |
| 9 | `vReadFieldCurvatureData` | 场曲 | 高 |
| 10 | `vReadFkDefocusPerStepData` | **每步离焦量** | **极高** |
| 11 | `vReadFFieldCurvatureData` | 场曲（F 族） | 高 |
| 12 | `vReadFocusLimitPulseData` | **对焦限位脉冲** | **极高** |
| 13 | `vReadFocusShiftData` | 焦点偏移 | 高 |
| 14 | `vReadFocusTruckingData` | **对焦追焦数据** | **极高** |
| 15 | `vReadImageMag4AmpData` | 放大率（幅） | 高 |
| 16 | `vReadImageMagData` | 放大率 | 高 |
| 17 | `vReadLowerRayData4SaEoAdaptor` | 下光线（适马 EO） | 中 |
| 18 | `vReadRelativeIllumData4SaEoAdaptor` | 相对照度（适马 EO） | 低 |
| 19 | `vReadSagittalRayData4SaEoAdaptor` | 弧矢光线（适马 EO） | 中 |
| 20 | `vReadUpperRayData4SaEoAdaptor` | 上光线（适马 EO） | 中 |
| 21 | `vReadVignettingData` | 暗角 | 低 |

（`vRead` 系列共 21 条，其中 3 条是畸变/场曲的重复族。）

## 2. 三个核心：DFD、每步离焦、追焦

### `vReadDFDLensData` —— DFD 的全部输入
DFD（Depth From Defocus）靠"两张不同焦点的模糊程度"算距离。它需要的镜头数据：
- 每个焦距/光圈下的 **PSF（点扩散函数）** 形状
- 各类像差（主光线、上下光线、弧矢、场曲）—— 正是第 2/9/10/17/19/20 项

**所以镜头固件里那些"81% 是数据"的大块，一大半就是喂给 DFD 的 PSF/像差表。** 这也解释了适马固件为什么数据占 81.3%（notes/08）：它把标定表塞得最满。

### `vReadFkDefocusPerStepData` —— 步 → 离焦 的换算表
**这是全篇最关键的一项。**

镜头马达是步进/脉冲驱动的，机身只知道"移动了多少步"，不知道"移动了多少离焦"。这张表给出 **每步对应的离焦量**，随焦距/光圈变化。

于是机身的 AF 循环是：

```
算目标离焦 Δd  →  查 FkDefocusPerStep  →  得步数 N  →  下发 DrvVel/N
```

**`FkDefocusPerStep` 不准则：要么过冲（来回振荡），要么欠步（慢）。** 这是"对焦慢"最容易被误判成"算法差"的地方 —— 实际是标定表精度问题。

**因此：想加速对焦，先验证 `FkDefocusPerStep` 在当前镜头/焦距下的准确性。** 方法：让镜头走 N 步，用 DFD 测实际离焦，两者比值即为标定误差。

### `vReadFocusTruckingData` —— 追焦标定
`Trucking`（实为 Tracking 的拼写）数据 = 追焦时镜头的位置响应特性：加速能力、最大速度、过冲特性。

**这是"为什么某些镜头追焦更稳"的答案来源**：不是算法不同，是这份表里记录的物理响应不同。

## 3. `ExFocusSpd` —— 扩展对焦速度

`vReadExFocusSpdData` 名字直白：**镜头自己声明的"对焦速度"档位表。**

它和机身侧 `BODY_HI/LO_THRESH_LENS_A–D`（notes/22）配成一对：
- 镜头报"我能多快"（`ExFocusSpd`）
- 机身定"我要求多准"（`BODY_HI/LO_THRESH`）
- 二者共同决定实际节拍

**这也是"改哪个参数能提速"的最终答案：两边都有旋钮，镜头报的速度上限是硬墙，机身阈值是软墙。** 只动软墙（阈值放松）会变快但抖动；只动硬墙（镜头限速）需要改镜头固件。

## 4. `SaEoAdaptor` 的含义

`4SaEoAdaptor` 后缀出现在 **6** 项里（主光线、畸变、上光线、下光线、弧矢、相对照度）。〔原写 7 项为笔误，见 notes/42 §4 复核〕

`Sa` = Sigma（适马），`Eo` = ？，`Adaptor` = 适配器。

**判断：这是"适马镜头适配层"专用的读取路径。** 因为适马 L 口镜头的光学设计数据格式与松下原厂不同，机身需要一组专门的读取函数来吃适马的数据格式。

**这解释了一个工程事实：适马 L 口镜头在松下机身上的 DFD 性能不如原厂 —— 不是不支持，而是走的是"适配器路径"，数据被转换过一次。**

有 **6** 项需要适配，说明适马的数据表结构与松下差异不小（对应 notes/08：适马 DATA 81.3%、结构完全不同）。
其中 5 项是光学（主光线、上/下光线、弧矢、相对照度）、1 项是几何（畸变）——**适配层解决的是光线追迹与照度，不是对焦本身**。

## 5. `vReadFocusLimitPulseData` —— 行程限位

机身必须知道镜头的**对焦行程两端各是多少脉冲**，否则无法判断"到头了"。

这也是改固件时的安全边界：**任何改步长/速度的尝试，都必须先确认限位表没被越过**。越限会触发 `lens focusDrive NG`（notes/22 第 7 节）。

## 6. 对"做笔记—移植—重写对焦模块"的意义

这 21 个 `vRead` 就是**机身与镜头之间的"数据契约"**。要重写对焦模块，必须先把这份契约读出来：

1. 先取 `FkDefocusPerStep`（步→离焦），这是唯一把"脉冲"变成"光学量"的桥；
2. 再取 `ExFocusSpd`（速度上限），定性能天花板；
3. 再取 `FocusLimitPulse`（行程），定安全边界；
4. 再取 `DFDLensData` + 像差族，供 DFD 使用；
5. 最后取 `FocusTrucking`，做追焦预测。

**顺序不能反**：没有第 1 项，后面全是无量纲数。

**而这份契约的实现在镜头固件里就是那些大块参数表（notes/08 段级解剖已定位），在机身固件里就是这 21 个 `vRead` 函数（本节已定位）。两侧首次对上了。**
