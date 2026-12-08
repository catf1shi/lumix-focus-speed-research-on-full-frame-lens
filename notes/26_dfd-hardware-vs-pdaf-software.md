# 26 · DFD 是 ISP 硬件引擎，PDAF 是软件路径 —— 所以两者能并行

> 直接回答早期提出的问题：「DFD 和 PDAF 能并行吗」。
> **答：结构上能，且本来就是并行的。** 因为 DFD 跑在 ISP 的专用硬件单元里、异步回调；PDAF 是独立的软件扫描路径。二者不在同一个执行域，但争同一份时间栅格。

---

## 1. DFD 的真实实现：ISP 引擎，不是软件算法

机身固件里 DFD 的全部实现都在 **ISP 侧**，接口是三个：

| 接口 | 偏移 | 作用 |
|---|---|---|
| `ISP_WriteDfdZmData` | `0x0217F4D0` 区 | 投送 DFD-ZM 参数 |
| `ISP_WriteDfdMeZmData` | `0x0217F258` 区 | 投送 DFD-ME-ZM 参数 |
| `isp_common_StatDfdZm` / `StatDfdMeZm` | `0x02174D30` / `0x02174D48` | 统计/回读 |

回调与超时：

```
(DFD_ZM_DATA_END)Isp_Manager_ExeCallback
(DFD_ME_ZM_DATA_END)Isp_Manager_ExeCallback
TOUT_E_NODFDZMCB
TOUT_E_NODFDMECB
```

**`..._DATA_END` + `TOUT_E_NO...CB`（callback）= 典型异步 DMA 模式：机身把参数写进引擎，引擎算完中断回调，超时则报错。** 这完全印证"DFD 是硬件加速，不是 CPU 逐像素算"。

寄存器级还有一层：

```
ZM_MIDEC_REG_DATA_DFD_DFD_ME_SEL
ZM_MIDEC_REG_DATA_DFD_ME_TRK_ME_SEL
```

**`MIDEC` 是数据投送通路，`SEL` 是模式选择位。** `TRK_ME` 后缀说明有一个"追踪-测量"变体，对应 AFC 追焦时的 DFD 用法。

## 2. DFD 参数结构（完整字段）

`0x01D008C8` 的 `[WriteDfdMeZmData (Input)]` 打印把结构逐字段列出：

```
write_dfd_me_zm_in->{
  request_id, process_id, picture_id,
  dfd_me_zm_info{
    format,
    address_lsi,                      ; LSI 侧地址（物理）
    lineoffset_byte,
    size_pix{ width, height },
    crop_area{ start_position{x,y}, size{width,height} },
    color,
    coefficients_h,                   ; ★ 水平 DFD 系数指针
    coefficients_v,                   ; ★ 垂直 DFD 系数指针
    gamma_table_x, gamma_table_y,     ; ★ gamma 表
    bitsel,
    wbgain_r, wbgain_gr, wbgain_gb, wbgain_b,   ; ★ 白平衡增益
    wbob_r, wbob_gr, wbob_gb, wbob_b            ; ★ 白平衡偏移
  }
}
```

**关键四项：`coefficients_h` / `coefficients_v` / `gamma_table_x,y` / `wb*`。**

- **`coefficients_h/v` 就是镜头标定的落点**：`vReadDFDLensData`（notes/25 第 3 项）读出来的 PSF/离焦系数，最终以"水平/垂直两组系数指针"投进 ISP。
- `gamma_table` 让 ISP 在非线性的传感器响应下正确换算模糊量。
- `wb gain/offset` 保证 R/G/B 三通道的模糊度可比 —— **不做白平衡归一，DFD 在不同色温下会算错距离**。

**结论：DFD 精度的上限由 `coefficients_h/v` 决定，也就是由镜头标定表决定。** 这解释了适马镜头 DFD 弱的原因（notes/25 第 4 节：走 `SaEoAdaptor` 转换路径）。

## 3. PDAF 是另一条路：纯软件

PDAF 相关模块（notes/22 第 1 节）：

```
af_pd_lens_drive.c     0x014E11F0
af_pd_scan.c           0x014E11F6 附近
judge_area.c           同区
```

**`scan` + `judge_area` = 扫描 + 区域判定，是 CPU 上跑的软件循环。** 没有 ISP 引擎，没有 DMA 回调。

PDAF 的物理输入是传感器里的相位检测像素对（左右两路），机身直接读 raw 数据算相位差。

**所以两条路的数据源都不相同：**
- DFD：读**同一帧的两张不同焦点图的模糊差异**（需要镜头动一次，取两帧）
- PDAF：读**同一帧内左右 PD 像素的相位差**（单帧即可）

## 4. 并行性判定：能，但要看清"共享什么"

| 维度 | DFD | PDAF |
|---|---|---|
| 执行域 | ISP 硬件单元（MIDEC 投送） | CPU 软件循环 |
| 完成方式 | 异步回调 `DFD_*_DATA_END` | 同步返回 |
| 每帧所需镜头动作 | **需要移动镜头取第二帧** | 不需要 |
| 依赖镜头标定 | **强依赖**（coefficients_h/v） | 弱依赖 |
| 超时机制 | `TOUT_E_NODFDZMCB` | 无（软件自带循环上限） |

**判定：**

1. **计算上可并行** —— ISP 算 DFD 的同时 CPU 可以算 PDAF，互不阻塞。这是硬结论，有独立执行域与独立回调。
2. **物理上争一件事：镜头位移。** DFD 必须让镜头动（取两个焦点），PDAF 不希望镜头乱动。**AFC 时若 DFD 要频繁取双帧，就会和 PDAF 的"稳定凝视"打架** —— 这是实测中"混合对焦偶发抖动"的结构原因。
3. **争同一个 VD 栅格**（notes/23）。DFD 取双帧要占 2 个栅格，PDAF 要 1 个。

**所以真实行为是"分时并行"：同一栅格内两条路都可跑，但 DFD 的双帧需求会把节奏拉长一倍。**

## 5. 对提速的直接意义

1. **DFD 的延迟下限 = 2 个 VD 栅格**（取两帧）。24p 下是 83 ms，60p 下 33 ms。**这是 DFD 天生的、改不掉的延迟。**
2. **PDAF 的延迟下限 = 1 个栅格**。所以高速场景应当**降权 DFD、加权 PDAF** —— 这也是为什么运动追焦时 PDAF 表现更好。
3. **能改的旋钮：`coefficients_h/v` 的精度**。若镜头标定表足够准，DFD 可以"一次到位"，减少二次修正，等效提速。**这是镜头侧唯一能通过"改数据"提升对焦的路径。**
4. **不能改的：DFD 的双帧本质。** 想消除 2 栅格延迟，只能不用 DFD。

## 6. 与早期结论的对账

早期用户问"DFD 和 PDAF 能并行吗"，当时只能从架构上推测。现在有代码级证据：

- `ISP_WriteDfdZmData/MeZmData` + 独立回调 ⇒ **硬件域独立**
- `af_pd_scan.c` + `judge_area.c` ⇒ **软件域独立**
- `DFD_ME_TRK_ME_SEL` ⇒ **存在专门的"追踪"模式**，说明设计者本来就打算让两者在 AFC 中同时工作

**设计意图是并行的；实测的"不够快"不是并行失败，而是 DFD 的双帧开销 + 镜头 MCU 单线程执行（notes/21 的 4 状态机）叠加。**
