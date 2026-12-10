# lumix-focus-speed-research-on-full-frame-lens

**L 卡口镜头侧固件的资料库与基础数据集** —— 面向所有 L 卡口相机固件的逆向开发，
不绑定机型，用于「相机固件调优 / 镜头固件开发」的镜头侧基础数据。

> 最重要的四篇：**[36 手动改固件操作手册](notes/36_manual-firmware-patching-guide.md)**（8 步流程 + 风险清单，当前版）、
> **[34 全库完整性总检](notes/34_all-firmware-integrity-scan.md)**（81 支无签名/无加密/无 CRC，任意字节可改）、
> **[30 机身参数体系为何是死代码](notes/30_body-param-selector-and-slots.md)**（52 项阈值的消费方从未链接）、
> **[22 机身-镜头联合分析](notes/22_body-lens-joint-analysis.md)**（tol 在机身侧，共享内存 + 索引字段）。
> 
> 配套：可直接烧写的补丁成品见 **[31](notes/31_lens-patch-artifacts-and-integrity.md)**（`patches/`）；
> 5 支同源代码的步长位置与现值见 **[35](notes/35_cross-lens-step-constant-location.md)**。
> 
> **重要更正**：[27 阈值矩阵](notes/27_body-focus-threshold-matrix.md) 的结构解读仍有效，但其消费方已被 [30](notes/30_body-param-selector-and-slots.md) 证明为**未链接的死模块**，数值层面不可改。

## 一句话结论

- 五家（松下、适马、徕卡、三阳、唯卓仕）共用 `LENS-UPDATE-FILE-SOF:` 容器与 **μT-Kernel 实时内核**。
- **松下是唯一大规模明文可反汇编**的一家：CODE 占 30.3%，有完整调试符号（140 个真实标识符）。
- 适马 81.3% 是低熵数据、代码 3.8%；**不是加密也不是压缩**，是原始参数/校准表（LZMA/XZ 2015 个偏移全失败）。
- 唯卓仕是唯一真密文（ENC 100%），明文只剩容器头与型号串。
- 适马 1 MB 档：52.3% 字节是跨型号共享的平台骨架，型号差异只占约 48%。

## 笔记索引

| # | 主题 | 内容 |
|---|---|---|
| [01](notes/01_plf-container.md) | plf 容器格式 | 五家共用的 SOF/EOH 容器、头字段布局 |
| [02](notes/02_panasonic-oem.md) | 松下原厂 | 型号 ID、任务表、名称锚点 |
| [03](notes/03_sigma-lmount.md) | 适马 L 卡口 | 型号流水号、尺寸档、抓取路径 |
| [04](notes/04_other-brands-and-af-implications.md) | 其它品牌与 AF 含义 | 徕卡/三阳/唯卓仕、对焦机制推断 |
| [05](notes/05_four-brand-plf.md) | 五家 plf 对照 | 五种方言逐字段对照 |
| [06](notes/06_lens-capability-baseline.md) | 镜头能力基线 | 81 支的能力与结构基线 |
| [07](notes/07_lens-by-lens.md) | 逐支清单 | 按品牌分表，一支一行 |
| [08](notes/08_segment-anatomy.md) | 段级解剖 | 877 段、熵/代码密度、五类划分 |
| [09](notes/09_version-history-and-diff.md) | 版本历史与差分 | 历史版可得性实测、横向差分 |
| [10](notes/10_rtos-kernel-evidence.md) | 内核级证据 | μT-Kernel、骨架/参数分界、LZMA 否证 |
| [11](notes/11_comm-params.md) | 通信参数逐支 | 身份/能力/位置驱动/校准表四层 |
| [12](notes/12_dev-optimization-checklist.md) | 开发优化清单 | 19 个调参项、优化抓手、先验证再改 |
| [13](notes/13_comm-link-layer.md) | 通讯链路层 | MCU/总线/时钟/帧/周期 |
| [14](notes/14_drive-aperture-stabilization.md) | 驱动/光圈/防抖 | 三层模型、推速参数、OIS 协同 |
| [15](notes/15_literal-pool-constants.md) | 常量池 | 三次收敛到 632 个可信常量 |
| [16](notes/16_cross-brand-comparison.md) | 五家横比 | 架构/代码量/61472 跨品牌 |
| [17](notes/17_focus-sequence-coordination-calibration.md) | 对焦时序/协同/标定 | 完整链路 + VCM 修正 |
| [18](notes/18_panasonic-base-and-modifiable-sites.md) | 基址确认与可改点 | 松下基址=0x08000000、字段名零引用、首批可改字节 |
| [19](notes/19_command-0x21-and-handler-family.md) | 命令 0x21 与 handler 族 | 唯一命令码、发送 API、0xF 纠错 |
| [20](notes/20_frame-encode-function.md) | 组包函数与帧结构 | 帧=索引+16位字、24 项、无 CRC、帧率上限 |
| [21](notes/21_write-interface-state-machine.md) | 写接口状态机 | 4 状态机、tbh 表、五通道 0xDC 间隔 |
| [22](notes/22_body-lens-joint-analysis.md) | 机身-镜头联合分析 | tol 在机身侧、共享内存、索引字段 |
| [23](notes/23_body-lens-sync-frequency.md) | 同步频率 | 同步=曝光帧率、七档栅格 4.2–41.7ms |
| [24](notes/24_body-lens-dual-is.md) | 双防抖协同 | DualState 八态、镜头 OIS 只 2 轴 |
| [25](notes/25_body-lens-calibration-contract.md) | 标定契约 | 21 项 vRead*Data、7 项适马专用 |
| [26](notes/26_dfd-hardware-vs-pdaf-software.md) | DFD 与 PDAF 路径 | DFD 走 ISP 硬件占 2 栅格、PDAF 软件占 1 |
| [27](notes/27_body-focus-threshold-matrix.md) | 机身阈值矩阵 | 52 项四维结构（消费方为死模块，见 30） |
| [28](notes/28_threshold-init-table-and-runtime-fill.md) | 阈值初始化表 | 20 对初值、运行时填充痕迹 |
| [29](notes/29_firmware-mod-playbook.md) | 改固件操作手册(前版) | 动哪里/怎么验证/顺序（已被 36 取代） |
| [30](notes/30_body-param-selector-and-slots.md) | 机身参数体系是死代码 | 16 槽零写入、族标识落指令区、cbz 回退 |
| [31](notes/31_lens-patch-artifacts-and-integrity.md) | 镜头补丁成品与校验 | 两档 plf 成品、三层校验全否 |
| [32](notes/32_header-layout-model-and-version.md) | 包头布局与版本字段 | 0x50 布局、型号码 17/17、无版本字段 |
| [33](notes/33_body-update-stack-and-signature.md) | 机身更新栈与签名 | lgn 模块组、NAND 分区、ecdsa 无引用、plf 熵 |
| [34](notes/34_all-firmware-integrity-scan.md) | 全库完整性总检 | 81 支无签名/无加密/无 CRC |
| [35](notes/35_cross-lens-step-constant-location.md) | 跨镜头步长定位 | 5 支逐字节同源、步长 40/36 因型号而异 |
| [36](notes/36_manual-firmware-patching-guide.md) | 手动改固件操作手册 | 8 步流程 + 风险清单（当前版） |
| [37](notes/37_twelve-lenses-no-step-path.md) | 12 支无步长路径 + 5 支补丁成品 | 误命中辨析（结构体偏移）、5 档保守补丁 |
| [38](notes/38_competitor-af-protocols-and-lumix-implications.md) | 竞品对焦协议（尼康Z/索尼E） | 三家链路拓扑对照、六个可参考点、小光圈降权 DFD 假设 |
| [39](notes/39_competitor-repos-e-mount-and-nikon-qemu.md) | 竞品开源仓库精读 | E卡口规范逐条、离焦单位机制、离轴跑焦机理、QEMU 仿真纪律、对38的六处校正 |
| [40](notes/40_borrowing-competitor-af-ideas-plan.md) | 借用友商思路优化 L 卡口对焦 | 可行边界、三条可借、镜头侧 P0 三件事、反向陷阱、分阶段执行表 |
| [41](notes/41_subject-detection-ai-in-firmware.md) | 主体识别（AI 识别）固件实态 | 尼康 resource744 解剖、数值剖面、拓扑重建、引擎在接线缺、四家可解性对比 |
| [42](notes/42_p0a-vread-field-audit.md) | P0-a 执行：21 项 vRead 复核 | FkDefocusPerStep 已在契约内、静态表 vs 每帧实时、call_count 判死、两处编码教训 |
| [43](notes/43_vread-call-timing-and-theoretical-frames.md) | P0-a 三项收尾：调用时机、理论帧数、死代码 | 基址定为 0x11C000000、串无引用（三条路径全 0）、判定事件驱动、N_min 算式、13.9% 死代码及其覆盖局限 |
| [44](notes/44_lumix-af-and-subject-detection-upgrade-plan.md) | 松下对焦 + 对象识别优化方案（工程规格版） | 四段定位法、驱动层钳步长与补触发、选择器 shim 三件（迟滞/最小保持/丢失外推）、区域下限、识别层不可及、验收指标 |
| [45](notes/45_nikon-z-af-teardown-and-lmount-mapping.md) | 尼康 Z 对焦拆解（EP03/EP04）与 L 卡口映射 | 假合焦三层（识别框≠测距窗 / 无 CDAF 精修 / 2013 追踪器与同色样式表）、EXPEED 6 外挂 850KB 灰度识别、11 针与 8 字节帧头补码校验、1000Hz 热线 vs 15Hz 驱动包、闭环仿真、镜头模型 L0–L3 分层 |
| [46](notes/46_what-nikon-z-teaches-s5m2.md) | 从尼康 Z 能学到 S5M2 什么 | 十条候选三分类（可学/可观测/不可移植）、五条落地（提 DFD 服务频率、按网格重算区域下限、显式升级链、链路序号校验、L1 时序）、两条使用结论（数毛切 AF-S、上限在马达） |

## 数据集（`data/`）

| 文件 | 行数 | 内容 |
|---|---|---|
| [lens_identity.csv](data/lens_identity.csv) | 81 | 每支的身份三元组（型号ID/名称/结构常量） |
| [header_byte_matrix.csv](data/header_byte_matrix.csv) | 240 | 头部 0x00–0x2F 逐字节常量矩阵（5 品牌） |
| [panasonic_param_matrix.csv](data/panasonic_param_matrix.csv) | 17 | 松下 17 支 × 8 参数族命中数 |
| [symbols_strict.csv](data/symbols_strict.csv) | 259 | 严格过滤的标识符全表（含覆盖型号） |
| [lens_capability.csv](data/lens_capability.csv) | 81 | 81 支能力基线（22 列） |
| [lens_full_analysis.csv](data/lens_full_analysis.csv) | 81 | 81 支深度分析（40 列） |
| [segment_map.csv](data/segment_map.csv) | 877 | 877 段：起止/占比/类别/熵/代码密度 |
| [segment_profile.csv](data/segment_profile.csv) | 8578 | 8 KB 窗口剖面（8578 行） |
| [skeleton_map.csv](data/skeleton_map.csv) | 704 | 公共骨架 vs 参数区（704 窗口） |
| [cross_model_diff.csv](data/cross_model_diff.csv) | 420 | 同档位横向差分（420 桶） |
| [rtos_evidence.csv](data/rtos_evidence.csv) | 491 | RTOS 证据串（491 条） |
| [magic_scan.csv](data/magic_scan.csv) | 194 | 17 种容器 magic 扫描结果 |
| [lzma_test.csv](data/lzma_test.csv) | 62 | LZMA/XZ 解压测试（2015 偏移，全失败） |
| [comm_symbols.csv](data/comm_symbols.csv) | 65 | 通信关键词命中串 |
| [feature_matrix.csv](data/feature_matrix.csv) | 81 | 功能关键词 × 逐支矩阵 |
| [strings_by_lens.csv](data/strings_by_lens.csv) | 25116 | 逐支可打印串（25116 条） |
| [firmware_tree.csv](data/firmware_tree.csv) | 98 | 固件文件树与尺寸 |
| [sigma_probe.csv](data/sigma_probe.csv) | 52 | 适马抓取探针记录 |
| [decompress_report.csv](data/decompress_report.csv) | 80 | zlib 解压否证记录 |
| [panasonic_inventory.csv](data/panasonic_inventory.csv) | 17 | 松下 17 支清单与型号码 |
| [tuning_items.csv](data/tuning_items.csv) | 9690 | 调参项字典解析（9690 条记录，19 项 TUNING） |
| [param_values.csv](data/param_values.csv) | 116 | 跨型号同名数值（116 项，含噪声，仅作线索） |
| [symbol_refs.csv](data/symbol_refs.csv) | 77 | 符号字符串→字面量引用扫描（全 0） |
| [link_keywords.csv](data/link_keywords.csv) | 442 | 通讯层关键词扫描（442 条命中） |
| [panasonic_field_sequence.csv](data/panasonic_field_sequence.csv) | 890 | 松下调试字段序列（890 条，驱动三层结构） |
| [literal_pool_float.csv](data/literal_pool_float.csv) | 632 | 字面量池浮点常量（632 项，可信） |
| [code_regions.csv](data/code_regions.csv) | 204 | 17 支松下代码区偏移与长度 |
| [cross_brand_arch.csv](data/cross_brand_arch.csv) | 15 | 9 个样本架构与解码率 |
| [cross_brand_literal.csv](data/cross_brand_literal.csv) | 14 | 跨品牌字面量池常量 |
| [cross_brand_summary.csv](data/cross_brand_summary.csv) | 7 | 各样本代码字节与常量数 |
| [leica_string_xref.csv](data/leica_string_xref.csv) | 557 | 徕卡字符串交叉引用（557 条） |
| [panasonic_modifiable_sites.csv](data/panasonic_modifiable_sites.csv) | 6 | 松下可改点清单（VA/文件偏移/原字节/风险） |

## 工具（`tools/`）

| 脚本 | 用途 |
|---|---|
| [build_repo.py](tools/build_repo.py) | 仓库骨架/清单构建 |
| [plf_probe.py](tools/plf_probe.py) | plf 头部探针 |
| [lens_capability.py](tools/lens_capability.py) | 能力基线提取 |
| [lens_full_analysis.py](tools/lens_full_analysis.py) | 40 列深度分析 |
| [segment_anatomy.py](tools/segment_anatomy.py) | 熵+代码密度自动分段 |
| [skeleton_map.py](tools/skeleton_map.py) | 公共骨架投票 |
| [cross_model_diff.py](tools/cross_model_diff.py) | 同档位逐字节差分 |
| [rtos_evidence.py](tools/rtos_evidence.py) | RTOS 证据串提取 |
| [magic_scan.py](tools/magic_scan.py) | 容器 magic 扫描 |
| [lzma_test.py](tools/lzma_test.py) | LZMA/XZ 解压测试 |
| [comm_params.py](tools/comm_params.py) | 头部常量/通信符号分析 |
| [symbols_strict.py](tools/symbols_strict.py) | 严格标识符提取 |
| [param_matrix.py](tools/param_matrix.py) | 参数族×镜头矩阵 |
| [feature_matrix.py](tools/feature_matrix.py) | 功能关键词矩阵 |
| [gen_lens_md.py](tools/gen_lens_md.py) | 由 CSV 生成逐支清单 |
| [tuning_dict.py](tools/tuning_dict.py) | 出厂调参项字典解析 |
| [param_values.py](tools/param_values.py) | 跨型号参数数值对比 |
| [symbol_refs.py](tools/symbol_refs.py) | 符号→字面量引用扫描 |
| [link_layer.py](tools/link_layer.py) | 通讯层关键词扫描 |
| [link_deep.py](tools/link_deep.py) | MCU/寄存器识别与上下文 dump |
| [link_clock.py](tools/link_clock.py) | 通讯外设标识符提取 |
| [periph_map.py](tools/periph_map.py) | 外设基址聚类 |
| [literal_pool.py](tools/literal_pool.py) | 字面量池常量提取（v3） |
| [code_float_pool.py](tools/code_float_pool.py) | 代码区常量扫描（v2） |
| [cross_brand_code.py](tools/cross_brand_code.py) | 架构识别（三架构竞速） |
| [all_literal.py](tools/all_literal.py) | 跨品牌字面量池提取 |
| [addr_table_scan.py](tools/addr_table_scan.py) | 地址表扫描（负结果） |
| [leica_xref.py](tools/leica_xref.py) | 徕卡字符串交叉引用 |
| [base_confirm.py](tools/base_confirm.py) | 基址对照 + 名字零引用 + 可改点取证 |
| [cmd_dispatch.py](tools/cmd_dispatch.py) | 命令分发器抽取与区间反汇编 |
| [site_scan.py](tools/site_scan.py) | 按 Thumb 编码统计结构偏移访问 |
| [frame_encode.py](tools/frame_encode.py) | 组包函数反汇编与帧索引提取 |

## 固件库（`firmware/`）

| 品牌 | 型号目录 | .plf 数 | 合计字节 | 路径 |
|---|---|---|---|---|
| leica | 1 | 1 | 7,205,527 | [firmware/leica/](firmware/leica/) |
| panasonic | 17 | 17 | 7,463,624 | [firmware/panasonic/](firmware/panasonic/) |
| samyang | 1 | 1 | 163,692 | [firmware/samyang/](firmware/samyang/) |
| sigma | 61 | 61 | 54,596,030 | [firmware/sigma/](firmware/sigma/) |
| viltrox | 6 | 1 | 333,658 | [firmware/viltrox/](firmware/viltrox/) |

逐支明细见 [07 逐支清单](notes/07_lens-by-lens.md) 与 [lens_identity.csv](data/lens_identity.csv)。

唯卓仕 L 口共 6 支，仅 AF 16mm F1.8 L 提供 SD 卡固件；其余 5 支目录内为 `STATUS.md` 事实表，无固件文件。

## 边界

- 不含任何来自厂商私有接口的数据：不使用他人设备序列号、不做旁路、不冒用身份。
- 全部素材来自公开下载渠道（官网、公开 CDN、公开下载页）。
- 熵/代码密度为启发式指标，只用于判断“可读性”，不用于量化“功能占比”。
- 符号存在 ≠ 功能存在：没带调试串的构建（strip）会让某族参数“看不见”，见 [11](notes/11_comm-params.md) 第 5 节。
