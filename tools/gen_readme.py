import os, csv, io

R = r"C:\Users\ni\Doubao\chats\2026-12-07\new-chat-10\repo_lens_focus\lumix-focus-speed-research-on-full-frame-lens"

def rows(p):
    try:
        with open(p, encoding='utf-8-sig') as f:
            return sum(1 for _ in csv.reader(f)) - 1
    except Exception:
        return None

NOTES = [
    ("01", "plf 容器格式", "notes/01_plf-container.md", "五家共用的 SOF/EOH 容器、头字段布局"),
    ("02", "松下原厂", "notes/02_panasonic-oem.md", "型号 ID、任务表、名称锚点"),
    ("03", "适马 L 卡口", "notes/03_sigma-lmount.md", "型号流水号、尺寸档、抓取路径"),
    ("04", "其它品牌与 AF 含义", "notes/04_other-brands-and-af-implications.md", "徕卡/三阳/唯卓仕、对焦机制推断"),
    ("05", "五家 plf 对照", "notes/05_four-brand-plf.md", "五种方言逐字段对照"),
    ("06", "镜头能力基线", "notes/06_lens-capability-baseline.md", "81 支的能力与结构基线"),
    ("07", "逐支清单", "notes/07_lens-by-lens.md", "按品牌分表，一支一行"),
    ("08", "段级解剖", "notes/08_segment-anatomy.md", "877 段、熵/代码密度、五类划分"),
    ("09", "版本历史与差分", "notes/09_version-history-and-diff.md", "历史版可得性实测、横向差分"),
    ("10", "内核级证据", "notes/10_rtos-kernel-evidence.md", "μT-Kernel、骨架/参数分界、LZMA 否证"),
    ("11", "通信参数逐支", "notes/11_comm-params.md", "身份/能力/位置驱动/校准表四层"),
    ("12", "开发优化清单", "notes/12_dev-optimization-checklist.md", "19 个调参项、优化抓手、先验证再改"),
    ("13", "通讯链路层", "notes/13_comm-link-layer.md", "MCU/总线/时钟/帧/周期"),
    ("14", "驱动/光圈/防抖", "notes/14_drive-aperture-stabilization.md", "三层模型、推速参数、OIS 协同"),
    ("15", "常量池", "notes/15_literal-pool-constants.md", "三次收敛到 632 个可信常量"),
    ("16", "五家横比", "notes/16_cross-brand-comparison.md", "架构/代码量/61472 跨品牌"),
    ("17", "对焦时序/协同/标定", "notes/17_focus-sequence-coordination-calibration.md", "完整链路 + VCM 修正"),
    ("18", "基址确认与可改点", "notes/18_panasonic-base-and-modifiable-sites.md", "松下基址=0x08000000、字段名零引用、首批可改字节"),
    ("19", "命令 0x21 与 handler 族", "notes/19_command-0x21-and-handler-family.md", "唯一命令码、发送 API、0xF 纠错"),
    ("20", "组包函数与帧结构", "notes/20_frame-encode-function.md", "帧=索引+16位字、24 项、无 CRC、帧率上限"),
    ("21", "写接口状态机", "notes/21_write-interface-state-machine.md", "4 状态机、tbh 表、五通道 0xDC 间隔"),
    ("22", "机身-镜头联合分析", "notes/22_body-lens-joint-analysis.md", "tol 在机身侧、共享内存、索引字段"),
    ("23", "同步频率", "notes/23_body-lens-sync-frequency.md", "同步=曝光帧率、七档栅格 4.2–41.7ms"),
    ("24", "双防抖协同", "notes/24_body-lens-dual-is.md", "DualState 八态、镜头 OIS 只 2 轴"),
    ("25", "标定契约", "notes/25_body-lens-calibration-contract.md", "21 项 vRead*Data、7 项适马专用"),
    ("26", "DFD 与 PDAF 路径", "notes/26_dfd-hardware-vs-pdaf-software.md", "DFD 走 ISP 硬件占 2 栅格、PDAF 软件占 1"),
    ("27", "机身阈值矩阵", "notes/27_body-focus-threshold-matrix.md", "52 项四维结构（消费方为死模块，见 30）"),
    ("28", "阈值初始化表", "notes/28_threshold-init-table-and-runtime-fill.md", "20 对初值、运行时填充痕迹"),
    ("29", "改固件操作手册(前版)", "notes/29_firmware-mod-playbook.md", "动哪里/怎么验证/顺序（已被 36 取代）"),
    ("30", "机身参数体系是死代码", "notes/30_body-param-selector-and-slots.md", "16 槽零写入、族标识落指令区、cbz 回退"),
    ("31", "镜头补丁成品与校验", "notes/31_lens-patch-artifacts-and-integrity.md", "两档 plf 成品、三层校验全否"),
    ("32", "包头布局与版本字段", "notes/32_header-layout-model-and-version.md", "0x50 布局、型号码 17/17、无版本字段"),
    ("33", "机身更新栈与签名", "notes/33_body-update-stack-and-signature.md", "lgn 模块组、NAND 分区、ecdsa 无引用、plf 熵"),
    ("34", "全库完整性总检", "notes/34_all-firmware-integrity-scan.md", "81 支无签名/无加密/无 CRC"),
    ("35", "跨镜头步长定位", "notes/35_cross-lens-step-constant-location.md", "5 支逐字节同源、步长 40/36 因型号而异"),
    ("36", "手动改固件操作手册", "notes/36_manual-firmware-patching-guide.md", "8 步流程 + 风险清单（当前版）"),
    ("37", "12 支无步长路径 + 5 支补丁成品", "notes/37_twelve-lenses-no-step-path.md", "误命中辨析（结构体偏移）、5 档保守补丁"),
]

DATA = [
    ("lens_identity.csv", "每支的身份三元组（型号ID/名称/结构常量）"),
    ("header_byte_matrix.csv", "头部 0x00–0x2F 逐字节常量矩阵（5 品牌）"),
    ("panasonic_param_matrix.csv", "松下 17 支 × 8 参数族命中数"),
    ("symbols_strict.csv", "严格过滤的标识符全表（含覆盖型号）"),
    ("lens_capability.csv", "81 支能力基线（22 列）"),
    ("lens_full_analysis.csv", "81 支深度分析（40 列）"),
    ("segment_map.csv", "877 段：起止/占比/类别/熵/代码密度"),
    ("segment_profile.csv", "8 KB 窗口剖面（8578 行）"),
    ("skeleton_map.csv", "公共骨架 vs 参数区（704 窗口）"),
    ("cross_model_diff.csv", "同档位横向差分（420 桶）"),
    ("rtos_evidence.csv", "RTOS 证据串（491 条）"),
    ("magic_scan.csv", "17 种容器 magic 扫描结果"),
    ("lzma_test.csv", "LZMA/XZ 解压测试（2015 偏移，全失败）"),
    ("comm_symbols.csv", "通信关键词命中串"),
    ("feature_matrix.csv", "功能关键词 × 逐支矩阵"),
    ("strings_by_lens.csv", "逐支可打印串（25116 条）"),
    ("firmware_tree.csv", "固件文件树与尺寸"),
    ("sigma_probe.csv", "适马抓取探针记录"),
    ("decompress_report.csv", "zlib 解压否证记录"),
    ("panasonic_inventory.csv", "松下 17 支清单与型号码"),
    ("tuning_items.csv", "调参项字典解析（9690 条记录，19 项 TUNING）"),
    ("param_values.csv", "跨型号同名数值（116 项，含噪声，仅作线索）"),
    ("symbol_refs.csv", "符号字符串→字面量引用扫描（全 0）"),
    ("link_keywords.csv", "通讯层关键词扫描（442 条命中）"),
    ("panasonic_field_sequence.csv", "松下调试字段序列（890 条，驱动三层结构）"),
    ("literal_pool_float.csv", "字面量池浮点常量（632 项，可信）"),
    ("code_regions.csv", "17 支松下代码区偏移与长度"),
    ("cross_brand_arch.csv", "9 个样本架构与解码率"),
    ("cross_brand_literal.csv", "跨品牌字面量池常量"),
    ("cross_brand_summary.csv", "各样本代码字节与常量数"),
    ("leica_string_xref.csv", "徕卡字符串交叉引用（557 条）"),
    ("panasonic_modifiable_sites.csv", "松下可改点清单（VA/文件偏移/原字节/风险）"),
]

TOOLS = [
    ("build_repo.py", "仓库骨架/清单构建"),
    ("plf_probe.py", "plf 头部探针"),
    ("lens_capability.py", "能力基线提取"),
    ("lens_full_analysis.py", "40 列深度分析"),
    ("segment_anatomy.py", "熵+代码密度自动分段"),
    ("skeleton_map.py", "公共骨架投票"),
    ("cross_model_diff.py", "同档位逐字节差分"),
    ("rtos_evidence.py", "RTOS 证据串提取"),
    ("magic_scan.py", "容器 magic 扫描"),
    ("lzma_test.py", "LZMA/XZ 解压测试"),
    ("comm_params.py", "头部常量/通信符号分析"),
    ("symbols_strict.py", "严格标识符提取"),
    ("param_matrix.py", "参数族×镜头矩阵"),
    ("feature_matrix.py", "功能关键词矩阵"),
    ("gen_lens_md.py", "由 CSV 生成逐支清单"),
    ("tuning_dict.py", "出厂调参项字典解析"),
    ("param_values.py", "跨型号参数数值对比"),
    ("symbol_refs.py", "符号→字面量引用扫描"),
    ("link_layer.py", "通讯层关键词扫描"),
    ("link_deep.py", "MCU/寄存器识别与上下文 dump"),
    ("link_clock.py", "通讯外设标识符提取"),
    ("periph_map.py", "外设基址聚类"),
    ("literal_pool.py", "字面量池常量提取（v3）"),
    ("code_float_pool.py", "代码区常量扫描（v2）"),
    ("cross_brand_code.py", "架构识别（三架构竞速）"),
    ("all_literal.py", "跨品牌字面量池提取"),
    ("addr_table_scan.py", "地址表扫描（负结果）"),
    ("leica_xref.py", "徕卡字符串交叉引用"),
    ("base_confirm.py", "基址对照 + 名字零引用 + 可改点取证"),
    ("cmd_dispatch.py", "命令分发器抽取与区间反汇编"),
    ("site_scan.py", "按 Thumb 编码统计结构偏移访问"),
    ("frame_encode.py", "组包函数反汇编与帧索引提取"),
]

def fw_summary():
    root = os.path.join(R, 'firmware')
    out = []
    for b in sorted(os.listdir(root)):
        bd = os.path.join(root, b)
        if not os.path.isdir(bd): continue
        dirs = [d for d in os.listdir(bd) if os.path.isdir(os.path.join(bd, d))]
        plfs = 0
        size = 0
        for dp, _, fs in os.walk(bd):
            for f in fs:
                if f.lower().endswith('.plf'):
                    plfs += 1
                    size += os.path.getsize(os.path.join(dp, f))
        out.append((b, len(dirs), plfs, size, f'firmware/{b}'))
    return out

md = []
A = md.append
A("# lumix-focus-speed-research-on-full-frame-lens")
A("")
A("**L 卡口镜头侧固件的资料库与基础数据集** —— 面向所有 L 卡口相机固件的逆向开发，")
A("不绑定机型，用于「相机固件调优 / 镜头固件开发」的镜头侧基础数据。")
A("")
A("> 最重要的四篇：**[36 手动改固件操作手册](notes/36_manual-firmware-patching-guide.md)**（8 步流程 + 风险清单，当前版）、")
A("> **[34 全库完整性总检](notes/34_all-firmware-integrity-scan.md)**（81 支无签名/无加密/无 CRC，任意字节可改）、")
A("> **[30 机身参数体系为何是死代码](notes/30_body-param-selector-and-slots.md)**（52 项阈值的消费方从未链接）、")
A("> **[22 机身-镜头联合分析](notes/22_body-lens-joint-analysis.md)**（tol 在机身侧，共享内存 + 索引字段）。")
A("> ")
A("> 配套：可直接烧写的补丁成品见 **[31](notes/31_lens-patch-artifacts-and-integrity.md)**（`patches/`）；")
A("> 5 支同源代码的步长位置与现值见 **[35](notes/35_cross-lens-step-constant-location.md)**。")
A("> ")
A("> **重要更正**：[27 阈值矩阵](notes/27_body-focus-threshold-matrix.md) 的结构解读仍有效，但其消费方已被 [30](notes/30_body-param-selector-and-slots.md) 证明为**未链接的死模块**，数值层面不可改。")
A("")
A("## 一句话结论")
A("")
A("- 五家（松下、适马、徕卡、三阳、唯卓仕）共用 `LENS-UPDATE-FILE-SOF:` 容器与 **μT-Kernel 实时内核**。")
A("- **松下是唯一大规模明文可反汇编**的一家：CODE 占 30.3%，有完整调试符号（140 个真实标识符）。")
A("- 适马 81.3% 是低熵数据、代码 3.8%；**不是加密也不是压缩**，是原始参数/校准表（LZMA/XZ 2015 个偏移全失败）。")
A("- 唯卓仕是唯一真密文（ENC 100%），明文只剩容器头与型号串。")
A("- 适马 1 MB 档：52.3% 字节是跨型号共享的平台骨架，型号差异只占约 48%。")
A("")
A("## 笔记索引")
A("")
A("| # | 主题 | 内容 |")
A("|---|---|---|")
for n, t, p, d in NOTES:
    A(f"| [{n}]({p}) | {t} | {d} |")
A("")
A("## 数据集（`data/`）")
A("")
A("| 文件 | 行数 | 内容 |")
A("|---|---|---|")
for f, d in DATA:
    n = rows(os.path.join(R, 'data', f))
    A(f"| [{f}](data/{f}) | {n if n is not None else '-'} | {d} |")
A("")
A("## 工具（`tools/`）")
A("")
A("| 脚本 | 用途 |")
A("|---|---|")
for f, d in TOOLS:
    A(f"| [{f}](tools/{f}) | {d} |")
A("")
A("## 固件库（`firmware/`）")
A("")
A("| 品牌 | 型号目录 | .plf 数 | 合计字节 | 路径 |")
A("|---|---|---|---|---|")
for b, nd, np, sz, p in fw_summary():
    A(f"| {b} | {nd} | {np} | {sz:,} | [{p}/]({p}/) |")
A("")
A("逐支明细见 [07 逐支清单](notes/07_lens-by-lens.md) 与 [lens_identity.csv](data/lens_identity.csv)。")
A("")
A("唯卓仕 L 口共 6 支，仅 AF 16mm F1.8 L 提供 SD 卡固件；其余 5 支目录内为 `STATUS.md` 事实表，无固件文件。")
A("")
A("## 边界")
A("")
A("- 不含任何来自厂商私有接口的数据：不使用他人设备序列号、不做旁路、不冒用身份。")
A("- 全部素材来自公开下载渠道（官网、公开 CDN、公开下载页）。")
A("- 熵/代码密度为启发式指标，只用于判断“可读性”，不用于量化“功能占比”。")
A("- 符号存在 ≠ 功能存在：没带调试串的构建（strip）会让某族参数“看不见”，见 [11](notes/11_comm-params.md) 第 5 节。")
A("")

io.open(os.path.join(R, "README.md"), "w", encoding="utf-8", newline="\n").write("\n".join(md))
print("README written, lines:", len(md))
print("\n".join(md[:14]))
