# 04 · 厂商差异：可测特性与固件分支

本篇只讲"从镜头固件里能看到什么差异"，不绑定任何机身。

## 1. 三个外部厂商的获取方式

### Leica

- 统一入口 `https://l-mount.com/en/firmware` 分 LEICA / PANASONIC / SIGMA 三栏，
  LEICA 栏跳 `https://leica-camera.com/en-US/downloads?field_media_document_topic=1074`。
- 该页是 Drupal，`download_area` 视图走 `POST /en-int/views/ajax`；但结果页 HTML 里
  已直接带静态链接，无需模拟 AJAX 就能取到：`/sites/default/files/SLLens12.plf`。
- 打包方式：**全系合包**，44 段、17 个型号名串。

### Samyang（三阳）

- 单篇资料页 `https://samyangtechmall.com/article/资料室/7/<no>`，
  直链 `https://samyangtechmall.com/exec/front/Board/download/?no=<no>&realname=<日期路径>.zip&filename=<名>.zip`。
- **主机必须是 `samyangtechmall.com`**，换 `lksamyang.com` 会 404。
- 列表页 `/article/资料室/7` 返回 68 字节（需 JS），批量抓取未打通；单篇可达。
- 已收 `AF 35-150mm F2-2.8 L v3.60`，zip 内唯一文件 `7801V360.plf`。

### Viltrox（唯卓仕）

- 扩展名 `.vtx` / `.bin`，更新方式为拖入 "Viltrox DFU" USB 盘。
- `https://viltrox.com/pages/download-center-1` 只暴露 PC/macOS 客户端，
  镜头固件直链尚未出现；未收录。

**横向结论**：联盟里只有 **松下 / 适马 / 三阳 / 徕卡** 四家用 `.plf`。
这就是本仓库能做的全部横向对比范围。

## 2. 四条硬事实

### 2.1 镜头 MCU 是 ARM32 / Thumb-2

- 松下固件里 `INITIAL_TSK` 前两词 `0x10038075`、`0x10061A6D` 都是奇数（Thumb 位）。
- 全文件 `bx lr`(0x4770) 418 处、`push {…,lr}` 67 处；ARM64 `ret` 为 0。
- 徕卡合包 `bx lr` 4892 处、适马明文样本 511–512 处，同为 Thumb 代码。

这条是架构事实，对"读哪一层代码"有直接意义：镜头侧的调度与驱动都在 Thumb 段里。

### 2.2 DFD 双曝光的任务层只属于松下

- `EXP1_TSK` / `EXP2_TSK` 在松下 17 支中的 8 支全部存在，且是独立任务。
- 徕卡、适马、三阳固件里都没有这两个符号，也没有松下的 `PSLFDH` 自描述段头。
- **判定：DFD 是松下自有实现，不是联盟标准。**

### 2.3 适马与三阳同平台

- `0x16` 同 `03 07`；`0x18` 同为 `e9 04`（59652/1257）；段数同 2；EOH 同 `0x45`。
- 型号 ID 落在相邻区间：Samyang `0x27801` vs Sigma `0x25003–0x26053`。
- 因此"适马这类包没有 DFD 任务层"的描述，对三阳同样成立。

### 2.4 厂商判定在头部两个字节

- `0x16` 实测三值：`02 07`（松下）、`03 07`（适马/三阳）、`01 07`（徕卡）。
- `0x1a` 在松下内部还会按镜头族分化（变焦 `07/0f/13/15`、定焦 `0a/19/01`）。
- 任何解析 `.plf` 的实现，第一步必然是读这两个字节。

## 3. 能力矩阵与盲区

`data/lens_capability.csv` 给 80 支镜头逐列事实（`dfd`/`ois`/`bluetooth`/`tsk`/`bx_lr`…）。
读法与统计见 `notes/06_lens-capability-baseline.md`。

必须强调的一条：**`tsk = 0` 只代表符号不可见，不代表硬件不存在**。
适马 5 支 OS 镜头（`100-400`、`60-600`、`150-600`、`70-200`、`500 F5.6`）在矩阵里
`ois` 也是 0，因为固件 strip 了符号。补证要靠实物规格、EXIF、通信抓包、或先解压再反汇编。

## 4. 下一步（按优先级）

1. **解压那 33 支高熵固件**：`bx_lr ≤ 10` 的样本，先确定压缩算法（对比段 1 与段 2 的解压前后长度），
   解压后才能真正读驱动与稳像实现。
2. **补 Samyang 其余型号**：用浏览器渲染列表页拿全部资料号，再按已知直链模式批量取。
3. **补 Viltrox**：从其固件指南页或 DFU 客户端更新包里提取 `.vtx` 样本。
4. **补 Leica 历史版本**：`SLLens11.plf` 等旧包若仍在 CDN 上，可做版本差分。
5. **段索引表**：把徕卡 44 段与 17 个型号名串一一对应，作为"合包"格式的完整样例。


## 6. 唯卓仕（Viltrox）：第五种方言，且数据区加密

2026-12 打通。站内 L 卡口共 6 支，只有 1 支提供 SD 卡包。

| 型号 | 版本 | SD 卡 `.plf` |
|---|---|---|
| AF 16mm F1.8 L | V2.0 | 已入库，333,658 B |
| AF 14mm F4.0 Air L | V1.3 | 仅电脑客户端 |
| AF 20mm F2.8 Air L | V1.3 | 仅电脑客户端 |
| AF 28mm F4.5 L | V1.3 | 仅电脑客户端 |
| AF 40mm F2.5 Air L | V1.2 | 仅电脑客户端 |
| AF 50mm F2.0 Air L | V1.4 | 仅电脑客户端 |

结构实测（`V0220200.plf`）：

- `0x16` = `06 07` —— 第五种厂商字节，与 `02 07`/`03 07`/`01 07` 并列
- `0x18` = 59915 —— 与徕卡完全相同，说明“结构版本”是联盟统一定义
- 2 段，`model_id` 169985，EOH 在 0x45，标记尾是 `LENS-UPDATE-FILE-EOH:Viltrox`
- EOH 后直接跟型号串 `AF 16/1.8 L` 与 14 位时间戳 `20261123000000`
- `bx_lr` = 5，段标记（PSLFDH/HDFLSP/PSLFDI/IDFLSP/PSLF00/EOPSLF）全 0，字符串区是伪随机 6 字节块

判定：**Viltrox 的数据区是密文，不是明文代码**。这支固件在能力矩阵里全 0（`dfd/ois/bt/segm/tsk`），
属于“加密导致不可测”，不能当作“没有该硬件”。

下载通道特殊点：`/filedownload/<id>` 会跳到 `Customer/FileDownloadVerifyPass`，要求 4 位图形验证码
（图在 `#vpic0`，地址 `FileUpload/Captcha?ran=...`，与 cookie 会话绑定）。纯 HTTP 抓取拿不到文件，
必须用浏览器会话取图识别后提交。步骤写在 `firmware/viltrox/README.md`。
