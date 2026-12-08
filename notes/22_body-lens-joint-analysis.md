# 22 · 机身与镜头联合分析：tol 在机身侧，不在镜头

> 把镜头侧（notes/18–21）的成果和机身固件（S5M2 V3.7 明文 `compress_pr_app.bin`，ARM64，BASE `0x11CA4C264`）放在一起看。
> **最大结论：对焦判定阈值 `tol` 不在镜头固件里，在机身固件的 `BODY_HI/LO_THRESH_LENS_A/B/C/D` 八项里。** 这解释了为什么在镜头侧怎么找都找不到。

---

## 1. 机身侧的镜头通信模块（实测清单）

这些是 `.c` 源文件名，以调试串形式留在明文里，可直接作为「模块边界」使用：

| 模块 | 文件偏移 | 含义 |
|---|---|---|
| `lensCommCtl.c` | `0x01D9D0F0` | 镜头通信控制（命令收发） |
| `lensDataProc.c` | `0x01DF4770` | 镜头数据处理 |
| `lensFocus.c` | `0x01E03A30` | 镜头对焦 |
| `lensReadCommand.c` | `0x01E04108` | 读命令 |
| `lensSequenceFunc.c` | `0x01E04680` | 命令序列 |
| `lensMemoryMap_defalut.c` | `0x01E040E0` | **镜头内存映射定义** |
| `lensTimer.c` | `0x01E071C0` | 镜头计时 |
| `lensZoom.c` | `0x01E071D0` | 变焦 |
| `lens_manager.c` | `0x01E093C0` | 管理器 |
| `lens_manager_thread.c` | `0x01E093E8` | 管理器线程 |
| `lensManagerThreadMain.c` | `0x01E03C88` | 线程主循环 |
| `lensManagerCreateData.c` | `0x01E03C70` | 管理数据创建 |
| `evm_lens.c` | `0x01D1668C` | EVM 镜头 |
| `lensLancRemoteControl.c` | `0x01E03C00` | LANC 遥控 |
| `af_pd_lens_drive.c` | `0x014E11F6` | **相位检测驱动镜头** |
| `af_pd_scan.c` / `judge_area.c` | 同区 | PD 扫描 / 区域判定 |

**这是机身侧「镜头」子系统的完整骨架，16 个模块，全部有地址。** 比在镜头侧盲扫高效得多。

## 2. tol 的真身：BODY_HI/LO_THRESH_LENS_x

八个参数，名字+结构完整可见（`0x01CE0DC0` 起）：

| 参数名 | 字符串偏移 | value_ptr |
|---|---|---|
| `BODY_HI_THRESH_LENS_A` | `0x01CE0DC0` | `0x0FA48AE8` |
| `BODY_HI_THRESH_LENS_B` | `0x01CE0DF8` | `0x0FA48AB0` |
| `BODY_HI_THRESH_LENS_C` | `0x01CE0E30` | `0x0FA48AB8` |
| `BODY_HI_THRESH_LENS_D` | `0x01CE0E68` | `0x0FA48AC8` |
| `BODY_LO_THRESH_LENS_A` | `0x01CE0EA0` | `0x0FA48B88` |
| `BODY_LO_THRESH_LENS_B` | `0x01CE0ED8` | `0x0FA48BA0` |
| `BODY_LO_THRESH_LENS_C` | `0x01CE0F10` | `0x0FA48BB8` |
| `BODY_LO_THRESH_LENS_D` | `0x01CE0F48` | `0x0FA48BD0` |

**四组 A/B/C/D + 高/低双阈值 = 迟滞比较器（hysteresis）**：进 `HI` 才算「到位」，退到 `LO` 才算「离开」。这正是对焦判定的标准形态，也解释了镜头侧 `HysDir`/`HysPos` 字段（notes/14）为什么存在——**迟滞的另一半在机身**。

**这意味着：想改对焦灵敏度，改这八个值就行，不用碰镜头固件。**

## 3. 参数描述表统一格式（关键结构）

`0x01CE0DC0` 起逐条记录，32 字节一条：

```
[name: 32B][value_ptr: 8B][type: 4B][pad: 4B]
```

实测样例：

```
01CE0DC0  42 4F 44 59 5F 48 49 5F ...   "BODY_HI_THRESH_LENS_A" + 0 填充
01CE0DE0  00 00 00 00 00 00 00 00
01CE0DE8  E8 8A A4 0F 01 00 00 00        value_ptr = 0x0FA48AE8
01CE0DF0  08 04 02 00 00 00 00 00        type = {0x08, 0x04, 0x02}
```

- `BODY_HI_LENS_A` 的 type 首字节 `0x04`，其余七项为 `0x01` → A 与其它不是同一子类（可能是「主阈值/备用阈值」之分）。
- 第二位 `0x04` 与 `0x01` 差异同样存在于 A 与 B/C/D 之间。

**这个格式就是 `getBlockOfValuesAtIndex` 的真身**：`名(32B) + 值指针(8B) + 类型(4B)`，按索引访问。镜头侧找不到「名字→值」映射的原因在此——**映射表在机身，镜头只有值**。

## 4. `0x0FA48xxx` 是什么段

八个 value_ptr 全部落在 `0x0FA48A00 – 0x0FA48BF0`，间隔 8 字节。

而明文 BASE 是 `0x11CA4C264` —— **`0x0FA48xxx` 明显低于明文段基址，不属于 compress_pr**。

`lensMemoryMap_defalut.c` 的存在给出解释：**这是「镜头内存映射」定义的地址段**，机身与镜头之间通过一块共享内存交换数据，阈值、状态、位置都在那里。

**这是本次联合分析最重要的结构判断**：机身↔镜头不是「一问一答的串口」，而是「**共享内存 + 索引式字段**」。这也回过头解释了镜头侧 notes/20 的帧格式为什么是「索引 + 16 位字」——**索引就是共享内存的字段号**。

## 5. 机身侧读参数的实现方式

`0x11CE72EB4` 起的标准序列：

```
adrp x0, #0x11CE72000
ldr  x19, [x0, #0xD10]     ; 取全局指针
ldr  w25, [x19]            ; 解引用读值
...
bl   #0x11CE4D084          ; 带 8 个参数的调用
```

**全局指针表集中在 `0x11CE72D10` 一带（步长 8）。** 这是机身侧访问所有「参数块」的唯一入口形态，比逐字符串搜引用快得多。

## 6. 「镜头延迟」是机身侧显式测量的

明文里有专门的日志：

```
[start] single mode[lens delay] test (%s())
[end]   single mode[lens delay] test (%s())
[start] burst  mode test (%s())
```

**说明松下自己就在测「镜头延迟」，而且单张/连拍分开测。** 这意味着：
- 固件里存在一个「镜头延迟」的可观测量，不是黑盒；
- 若能在实机上打开这条日志（通常需要工程模式），就能直接拿到延迟数值，**不必靠逻辑分析仪**。

这是本轮最有实用价值的一条线索。

## 7. 失败路径（改固件时的安全网）

| 字符串 | 偏移 | 含义 |
|---|---|---|
| `lens focusDrive NG` | `0x01E04698` | 对焦驱动失败 |
| `WOBRING_FOCUS_ERROR` | `0x01E093C0` | wobbling 对焦错误 |
| `[ASSERT] vReadVignettingData` | `0x01E04680` 附近 | 暗角数据读失败 |
| `[ASSERT] readBIS` | `0x01E04108` 附近 | BIS 读失败 |
| `sync_cam_lens_MfControl[LensState]` | `0x01D0D6E9` | 手动对焦状态同步 |
| `[EvmCommand][STOP]/[START][FAR]/[START][NEAR]` | `0x01D0D711+` | 手动对焦远/近命令 |

**`focusDrive NG` 与 `WOBRING_FOCUS_ERROR` 是两条独立的失败上报**，说明「步进驱动失败」和「wobble 闭环失败」分开判。改参数后如果只出现其中一条，能反推改的是哪条路径。

## 8. 联合结论：对焦速度到底被谁限住

把两侧放在一起，链路终于完整：

```
机身 AF 状态机 (VA 0x11CD966DC, notes:机身)
  ↓ 判定区域/网格  7*row+24+col 位图表
  ↓ 算目标位置
机身 lensCommCtl / lensSequenceFunc
  ↓ 写共享内存（0x0FA48xxx 段，索引式字段）
镜头 CmdTsk 收帧 (notes/13)
  ↓ 分发器 0x08042A00 (notes/18)
  ↓ handler 族，命令 0x21 (notes/19)
  ↓ 组包 0x0802DDCC：索引5=命令 / 6-0xE=参数9字 / 0xF+=数据 (notes/20)
  ↓ 写接口 0x08039E7C：4状态机 (notes/21)
镜头 FocTsk 驱动，末段闭环
  ↓ 上报 NowPos/Result
机身 用 BODY_HI/LO_THRESH_LENS_x 判到位（迟滞）
```

**四个结论：**

1. **tol 在机身**（八个值，`0x0FA48A00–0x0FA48BF0`）。改对焦灵敏度不必碰镜头。
2. **协商走共享内存，不是串口问答**。所以「帧」不是网络包，是**内存字段刷新**；`索引 + 16 位字` 就是字段号+值。
3. **速度上限有三层**：机身调度频率（谁决定多久刷一次共享区）、共享区字段数（24 项）、镜头侧 4 状态机执行。前两层在机身，第三层在镜头。
4. **镜头侧能改的只剩「收到目标后怎么走」**（步长 `sl+0x28`、状态机分支），改不了「多久收到一次」。

**因此提速的正确顺序是：先改机身（调度频率 / tol / 帧间隔），再考虑镜头。** 反过来做无效——这是本研究到现在最明确的行动结论。

## 9. 下一步（都能离线做）

1. 从 `0x11CE72D10` 指针表反推：哪些 Ce 指针指向 `0x0FA48xxx`，即可列出**全部**通过共享内存交换的字段（不止 8 个阈值）。
2. 反汇编 `lensCommCtl.c` 所在区的函数，找「写共享区 → 等 flags」的循环，量出机身侧一帧调度的实际周期。
3. 找 `[lens delay] test` 的代码位置，看它读哪个计数器 —— 若能量化，就不必上逻辑分析仪。
4. 把 `BODY_HI/LO_THRESH_LENS_A..D` 的四个 type 字段含义解出来（`0x08/0x04/0x02` 三分量疑似 min/max/step）。
