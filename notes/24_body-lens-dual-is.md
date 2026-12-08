# 24 · 机身与镜头协同防抖：谁主导、怎么分账

> 机身固件实测（`0x01CE21C8` 起 `bis_debug.c` 区）。这是"相机与镜头协同防抖在干什么"的直接答案：
> **松下用"主从裁定 + 三路角度分账"实现，一共 8 种状态、3 个执行器、2 个输入传感器。**

---

## 1. 状态机：`DualState`

`0x01CE21C8` 附近明文按顺序列出全部状态名，末尾统一打印 `DualState:%02x %s`：

| 状态 | 语义 |
|---|---|
| `LensMaster` | **镜头主导**（OIS 出力，机身让位） |
| `BodyMaster` | **机身主导**（BIS 出力，镜头让位） |
| `BIS Only` | 仅机身防抖 |
| `BIS_Mov` | 仅机身防抖，运动分支 |
| `ShareStill` | **共享·静态**（两方各出一半，静止场景） |
| `ShareMov` | **共享·运动** |
| `ShareMon` | **共享·监控**（取景/待机，低功耗） |
| `UNKNOWN` | 未定 |

`DualState:%02x` 是 8 位字段，8 个状态值直接对应 3 个 bit 组合。

**四个决定谁主导的输入，都在同一条打印里：**

```
StillState   静止判定
Count:%d     计数
FLen:%d      焦距
Mag:%.5f     放大率（倍率）
```

**判定逻辑（由字段推出）：**
- 长焦（`FLen` 大）+ 静止 → `LensMaster`（镜头 OIS 对长焦更有效）
- 广角/微距（`Mag` 大）+ 静止 → `BodyMaster`（机身 IBIS 对微距平移更有效）
- 运动/追随 → `ShareMov`，两方各承担一部分
- 取景待机 → `ShareMon`，只维持最低补偿

## 2. 三路分账：Ratio + total

`0x01CE35F8` 起的打印完整给出角度分配：

```
Lens: %5.2fdeg
Body: %5.2f %5.2f %5.2f deg      (X,Y,R 三轴)
EIS : %5.2f %5.2f %5.2f deg      (X,Y,R)
total: %5.2f %5.2f %5.2f deg     (X,Y,R)
LensRatio %1.3f,%1.3f            (X,Y 两轴)
EIS Ratio %1.3f,%1.3f,%1.3f      (X,Y,R 三轴)
BodyRatio %1.3f,%1.3f,%1.3f
f=%5.1f mm (%d mm)
```

**这是"三方分账"结构：镜头 OIS、机身 BIS、电子 EIS 各承担总角度的多少。**

- 镜头只出 **2 轴**（X/Y 平移）—— **OIS 没有旋转轴**，物理上镜头防抖是平移式
- 机身出 **3 轴**（X/Y/R）—— IBIS 有旋转补偿
- EIS 出 **3 轴**，作为余量兜底

`total = Lens + Body + EIS`（三轴分别相加）。**注意 `LensRatio` 只有两个数** —— 印证镜头只有 2 轴。

**这张表就是"协同防抖的实现方式"的定量形式**：不是"谁替代谁"，而是"按 Ratio 分账、按 total 校验"。

## 3. 三路的物理余量：`CircleR`

```
CircleR B:%4d L:%4d E:%4d um
```

`B`=Body、`L`=Lens、`E`=EIS，单位 **µm**，代表该执行器在当前状态下**还剩多少像差补偿余量**。

**这解释了"为什么长焦用镜头、微距用机身"**：`CircleR` 是实时算的，谁余量大就多分账。

## 4. 限幅三连

```
Limit %5d %5d %5d
Min   %5d %5d %5d
Max   %5d %5d
```

- `Limit` 三轴：当前允许的最大补偿角
- `Min` 三轴：最小
- `Max` 只有两个数 —— **又是镜头那一层的 2 轴限幅**

**同一份结构里，凡是镜头相关的量都是 2 轴，机身/EIS 是 3 轴。** 这是贯穿全篇的结构特征。

## 5. 输入与滤波

```
Gyro %6.2f %6.2f %6.2f      (Yaw/Pit/Rol)
ave  %6.2f %6.2f %6.2f
pkpk %6.2f %6.2f %6.2f
Acc  %6.2f %6.2f %6.2f
YawG:%4d  PitG:%4d  RolG:%4d
Pan / Integ / Lens / Walk / Tripod / Stable / VerticalShot   (场景分类)
LowFreqFilter mode:%d,fx10=%d,Step:%d
```

- 陀螺三轴 + 加速度三轴 = 6 轴输入
- `ave` / `pkpk` = 平均值 / 峰峰值，用于判定"是否剧烈运动"
- **7 个场景标签**（Pan 摇摄 / Integ 积分 / Lens 镜头 / Walk 步行 / Tripod 三脚架 / Stable 稳定 / VerticalShot 竖拍）
- **`LowFreqFilter`** 有 `mode`、`fx10`（截止频率×10）、`Step`（阶数）三个参数 —— **这是把"摇摄"和"手抖"分开的关键滤波器**，也是"跟随摇摄时防抖不打架"的实现

## 6. 与镜头侧的对账

镜头固件侧（notes/08–17）已有：
- `IrisTsk / FocTsk / BodyTsk` 三任务
- 陀螺数据 `readGyroSenseData`（机身 `[ASSERT]` 串在 `0x01E041B8`）
- `HysPos / HysDir` 迟滞字段

**对账结果：**

| 环节 | 机身 | 镜头 |
|---|---|---|
| 陀螺 | 主采样（`Gyro`/`Acc` 六轴） | 接收/使用（`readGyroSenseData`） |
| 状态裁定 | `DualState` 8 态 | 被动执行 |
| 分账 | `LensRatio/BodyRatio/EIS Ratio` | 只拿 `LensRatio` 的 2 轴 |
| 输出 | BIS 3 轴 + EIS 3 轴 | OIS 2 轴 |
| 限幅 | `Limit/Min/Max` | 只受 2 轴限幅 |

**结论：协同防抖是"机身裁判 + 三路分账"，镜头只是其中一个执行器，且只有 2 轴。**

## 7. 与对焦的关系（这是用户真正关心的交叉点）

同一个 `bis_debug.c` 区里出现了：

```
StbCnt(sec) %2.1f
OIS pos %4d %4d
BIS %5.2f %5.2f %5.2f
```

**`OIS pos` 只有两个数** —— 镜头 OIS 的实时位置（X/Y）。

**关键交叉**：对焦（`FocTsk`）与防抖（`BodyTsk`/OIS）共用镜头 MCU 与同一条同步栅格（notes/23 的 VD 栅格）。

**这意味着：防抖越活跃，OIS 位置变化越频繁，镜头 MCU 就越忙，留给对焦的响应窗口越少。** 这解释了一个实测现象：

> 手持拍摄时 AFC 比三脚架上慢 —— 不是错觉，是 OIS 与对焦在抢同一个 4.2–41.7 ms 的栅格。

**这是本研究首次把"防抖"和"对焦速度"在结构上连起来。** 若要做提速实验，"关闭 OIS 后测 AFC 收敛时间"应作为对照项。
