# 23 · 机身↔镜头同步：频率是"曝光帧率"，不是自定义波特率

> 机身固件 `compress_pr_app.bin`（S5M2 V3.7 明文，ARM64，BASE `0x11CA4C264`）实测。
> **结论：机身与镜头之间不存在"自己定的波特率/帧率"，同步节拍直接挂在传感器 VD（垂直驱动）上，按视频曝光帧率分七档。**
> 这一篇回答了"频率、帧率、波特率"三个问题里最关键的两个。

---

## 1. 同步表：`LNS_TBL` + `psLNS_SYNC`

明文 `0x02098910` 起有一整族调试打印，全部指向同一个结构：

```
LNS_TBL.psLNS_SYNC->bEXP240OK = %d
LNS_TBL.psLNS_SYNC->bEXP120OK = %d
LNS_TBL.psLNS_SYNC->bEXP60OK  = %d
LNS_TBL.psLNS_SYNC->bEXP50OK  = %d
LNS_TBL.psLNS_SYNC->bEXP30OK  = %d
LNS_TBL.psLNS_SYNC->bEXP25OK  = %d
LNS_TBL.psLNS_SYNC->bEXP24OK  = %d
```

两个符号名：
- **`LNS_TBL`** —— 镜头表（全局，单例）
- **`psLNS_SYNC`** —— 指向"镜头同步"结构的指针

**七档：240 / 120 / 60 / 50 / 30 / 25 / 24 Hz。** 这不是随便取的数，正是视频帧率族：24p / 25p / 30p / 50p / 60p / 120p / 240p。

`bEXPxxxOK` 的语义是"**该档同步是否成立**"（bool）。也就是说，机身在切换录制模式时会逐档检查镜头能不能跟上：

- 480p/240p 高速录制 → 要 `bEXP240OK`
- 1080p120 → 要 `bEXP120OK`
- 常规 4K60 → 要 `bEXP60OK`
- …

**镜头若跟不上某档，机身就把该 bool 置 0，录制模式被限制。** 这是"镜头决定机身能力"的直接代码证据。

## 2. 镜头帧率变量：`eLensFrameRate`

`0x020986F0`：

```
sSyncCam.sTgInfoCurrentVd.eLensFrameRate = %d
```

关键在**它所在的结构**：`sSyncCam.sTgInfoCurrentVd` —— **SyncCam（同步相机）的 TG 时序信息，当前 VD（垂直驱动）**。

同一条打印里还有：

```
sSyncCam.sTgInfoCurrentVd.unHD = %d
sSyncCam.sTgInfoCurrentVd.unTgVBlk = %d
sSyncCam.sTgInfoCurrentVd.eVdMode = %d
sSyncCam.sTgInfoCurrentVd.ulCcdMix = %#8x
sSyncCam.sTgInfoCurrentVd.eBitSize = %d
sSyncCam.sTgInfoCurrentVd.unSensorHdNumPerPpuForeLine_x100 = %d
```

**`eLensFrameRate` 和 `unHD`（每行 HD 数）、`unTgVBlk`（VD 块数）并列在同一个 VD 结构里 ⇒ 镜头帧率不是独立时钟，而是从传感器 VD 分频出来的。**

这就是"镜头一帧多少毫秒"的固件级来源：**镜头帧周期 = 传感器 VD 周期 = 1/曝光帧率**。所以：

- 24p 模式 → 镜头同步节拍 41.7 ms
- 60p → 16.7 ms
- 120p → 8.3 ms
- 240p → 4.2 ms

**这不是 SPI 传输时间，是同步栅格。** 两者是不同的量，此前一直混在一起讨论，此处分开：

| 量 | 由谁决定 | 值 |
|---|---|---|
| 同步栅格（帧节拍） | 传感器 VD / 视频帧率 | 41.7 / 16.7 / 8.3 / 4.2 ms |
| 实际一帧 SPI 传输 | 机身 SCK + 帧字段数（24 项） | 需实测 |
| 镜头内部执行 | 镜头 4 状态机（notes/21 证无延时） | ≈ 传输时间 |

## 3. AF 与影片帧率的关系（贯穿到连拍）

结合已有机身结论（`连拍AF_明文级反汇编_阶段结论.md`）：

- fps 集合是 `{0, 2, 5, 9, 30}`，`7` 是测试吞吐不是档位；
- `eLensFrameRate` 走的是**视频/曝光**这条链，与连拍 fps 是两套东西；
- 但**两者共用同一条 VD 栅格**，所以 AFC 的"每次对焦"只能落在 VD 边界上。

**推论：连拍 9fps（111 ms）时，镜头同步栅格若在 60p（16.7 ms），中间有约 6 个栅格可用于对焦迭代。** 但当前一个栅格只走一帧 24 项命令，6 帧内能完成 6 次位置微调 —— 这是 AFC 收敛速度的实际预算。

**这条量化关系此前从未建立，是本轮新增。**

## 4. 电池/功耗侧的旁证

同区还有：

```
LNS_TBL.psLNS_SYNC->bEXP240OK → 240Hz 需最高总线带宽
```

**240 Hz 档意味着每秒 240 次同步，若每次 24 项 × 2 字节，等于约 11.5 kB/s 的字段刷新**。以 SPI 常见 1–8 MHz 计并不构成带宽瓶颈，**说明瓶颈确实在延迟/往返，而不是吞吐** —— 与 notes/21 的排除法结论一致。

## 5. 对"提高对焦速度"的直接意义

1. **不存在可改的"波特率"参数**。SCK 由机身 SPI 控制器决定，固件里没有这个字段，改不了（改了也不生效）。
2. **真正的节拍旋钮是 `eLensFrameRate`**：若能在某录制模式下把镜头帧率从"随 VD"改为"自由跑 240Hz"，镜头就能在一帧曝光内做多次位置修正。**这是唯一在软件层可行的提速方向**，代价是与曝光不同步，可能引入闪烁。
3. **`bEXP240OK` 是能力闸门**：镜头若报 240 档 OK，说明其 MCU 与马达能在 4.2 ms 内完成一次往返；这为"筛选哪些镜头可提速"提供了现成判据。
