# 04 · 其他 L 卡口厂商与对 S5M2 AF 的结论

## 1. 三个外部厂商的现状

### Leica

- 统一入口 `https://l-mount.com/en/firmware` 分 LEICA / PANASONIC / SIGMA 三栏，
  LEICA 栏跳到 `https://leica-camera.com/en-int/downloads`。
- 该页是 Drupal 渲染（1.19 MB HTML），**无任何静态 `.lfu` / `.zip` 链接**，下载项由
  AJAX 动态渲染，尚未定位到其 JSON 端点。
- 已知格式：Leica 固件为 `.lfu`（Leica Firmware Update），机身与镜头共用同一后缀。
- 状态：**待补**。优先猜测端点：`/en-int/downloads?f[0]=product_family:...` 的
  Drupal Views AJAX 视图，或 `/en-int/api/downloads`。

### Samyang（三阳）

- L 卡口新镜头已放弃 Lens Station，改为 **机身内更新**：固件文件放 SD 卡根目录，
  由相机菜单执行刷写（示例：AF 35-150mm F2-2.8 L，Version 3.6）。
- 旧路线：`.hex` 文件 + Lens Manager 桌面软件。
- 入口：`https://www.lksamyang.com/en/support/support-download.php?sub_type=2`、
  `https://samyangtechmall.com/article/자료실/7/4152`。
- 意义：Samyang 走"机身内更新"说明 **L 卡口机身必须能解析第三方固件包**——
  这对我们研究机身侧 `lgn_plfupdate.c` 的厂商分支逻辑是直接证据。

### Viltrox（唯卓仕）

- 扩展名 `.vtx` / `.bin`，更新方式是把文件拖进名为 **"Viltrox DFU"** 的 USB 盘。
- 入口：`https://viltrox.com/pages/download-center-1`，另有 PC 客户端 Viltrox Lens。
- 状态：**待补**，直链未取到。

**横向结论**：联盟里只有**松下与适马用 `.plf`**，Leica 用 `.lfu`，Samyang/Viltrox 用
各自格式 + 各自更新工具。所以"联盟共用一套容器"只在 `.plf` 两者之间成立——
真正可对比的样本就是本仓库已收的 17 + 52 支。

## 2. 对 S5M2 对焦研究的四条硬结论

### 2.1 镜头侧改造这条路基本封死

- 镜头 MCU 是 **ARM32 / Thumb-2**，机身是 **ARM64**。算法不可直接搬运。
- 松下 9 支固件符号被 strip、适马 52 支全无符号且 25 支代码段疑似压缩。
- 刷写链路在机身侧闭环（`lgn_plfupdate.c` + `lens_manager_thread`），
  且带型号名锚点（`LUMIX S 50/F1.4` 等 32 字节定长串）做身份校验。
- **结论：改造重心只能落在机身 `/06_compress_pr` 里的 AF 编排层。**

### 2.2 DFD 双曝光是镜头侧独立节拍，不是机身逐帧触发

- `EXP1_TSK` / `EXP2_TSK` 在 8 支带符号固件里全部存在，且是**独立任务**。
- 含义：镜头要先跑完两次曝光才产出 PSF 差异数据，机身才能算深度。
- 在机械快门连拍里，"镜头动一下 → 曝两帧 → 算 PSF → 再动"与"每秒 9 次开帘"天然冲突，
  这正是机械 H + AFC 只有 7 fps 的物理来源之一。

### 2.3 适马镜头在 S5M2 上大概率只走 PDAF

- 适马固件无 `EXP1/EXP2` 任务、无 `PSLFDH` 段标记、无松下式双曝光头。
- 所以在 AFC 决策里，"松下原厂镜头"和"适马镜头"走的是两条不同分支。
- **实测建议**：同一机位分别用 S-R2060 与适马 28-70 F2.8 拍 AFC 连拍，比较合焦率曲线；
  若适马明显更依赖机身前馈预测，则说明 DFD 分支没被启用。这是可验证的预测。

### 2.4 真正的优化入口在机身 L1/L2 层

结合索尼 E 卡口的三条调度哲学（Lag-2 点单、结果过期外推、指令打包）：

| 层 | 改动 | 对应病根 |
|---|---|---|
| L0 节拍源 | AF 从"每张一次"改为"按帧驱动" | 机械档 AFC 与 AFS 差 31.8 ms |
| L1 指令流水 | "确认-放行"改为"点单-超时放行"，用位移预测兜底 | 每张要等 AF 确认才许开帘 |
| L2 分区调度 | 7 个 PDAF 分区热/冷分级，冷区降频 | 每帧调 7 次 `0x11CD9DB84` |
| L3 仲裁 | AF 与连拍解耦边界；SH30 不动 | 33.3 ms 周期下 AFC 照样跑满 30 张（Δ=0），说明算力不是瓶颈 |

`ctx+0x5F0` 取值集合实测为 `{0, 2, 5, 9, 30}`，**全镜像无一处写 7** ——
机械 H + AFC 的 7 fps 是编排结果，不是可改常量。这条已在机身侧证实，
镜头侧数据（本仓库）与它不矛盾：镜头没有能力"多给"帧。

## 3. 下一步（按优先级）

1. **补 Leica `.lfu`**：定位 Drupal AJAX 端点，取 1–2 支 SL 镜头固件，验证是否也是联盟容器。
2. **补 Samyang / Viltrox**：各取 1 支，确认它们进机身 `lgn_plfupdate` 时走哪条分支。
3. **适马 vs 松下 AFC 实测**：同一机位、同一目标、同一曝光，读 EXIF `SubSecTimeOriginal`
   比较每张间隔，验证 2.3 的预测。
4. **松下 V2.7 明文**：现有镜像是 S5M2 V3.7，用户机是 S5M2X V2.7，需补 `06_compress_pr`。
