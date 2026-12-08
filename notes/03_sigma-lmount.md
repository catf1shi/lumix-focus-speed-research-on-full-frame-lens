# 03 · Sigma L 卡口全系（61 条索引 / 52 个唯一固件）

## 1. 获取方式（可复跑）

```bash
# 1) 列表页：拿到全部 L 卡口产品详情页
https://www.sigma-global.com/en/support/firmware/?category=lenses&mount=l-mount
# 2) 详情页里的下载按钮是前端占位：
<div class="m-btn" data-modalelm-resource-id="9671">Download (257.1KB)</div>
# 3) 资源 ID → 许可协议片段 → 真实文件名（关键，此前一直卡在这一步）
https://www.sigma-global.com/en/support/include/license_agreement/detail_<id>.inc
#    其中含  /en/support/download/<Sxxxxxxx>.plf
# 4) 直下
https://www.sigma-global.com/en/support/download/S0090121.plf
```

`common/js/support_firmware.js` 只做 mount/os 切换，不含下载 URL 构造；
下载逻辑在 `common/js/common.js` 的 `$('[data-modalelm-resource-id]')` 处理里，
拼出 `langDir + 'support/include/license_agreement/detail_' + id + '.inc'`。

## 2. 覆盖范围

61 条型号条目 → 52 个唯一 `.plf` 文件（部分型号共用同一固件，如 `45mm F2.8 DG DN` 与
`45mm F2.8 DG` 同用 `S0030170.plf`）。系列分布：

- **Art**：35 条（含 DG HSM 单反改口系列 10 支 + DG DN 系列）
- **Contemporary**：20 条
- **Sports**：5 条（150-600 / 60-600 / 70-200 / 500 / 200mm F2）

## 3. 尺寸档与结构

| 尺寸 | 支数 | 归属 |
|---|---|---|
| 263,258 B | 16 | APS-C `DC DN` 小镜头（16/30/56mm F1.4、18-50 F2.8、10-18 F2.8、23mm F1.4…） |
| 525,402 B | 2 | 少量定焦 |
| 1,049,690 B | 28 | 全画幅主力（Art DG DN / Contemporary DG DN） |
| 1,311,834 B | 1 | Sports 60-600 |
| 1,573,978 B | 3 | Sports 70-200 / 500 / 200mm F2 |
| 2,361,472 B | 1 | Contemporary 100-400 |
| 2,885,760 B | 1 | Sports 150-600 |

段数：**50 支 = 2 段（EOH @0x45），2 支 = 4 段（EOH @0x6B）**。
4 段的两支正是体积最大的长焦（100-400、150-600）——段数随"变焦 + OS 复杂度"增长。

## 4. 型号 ID 编码

`0x20` 处 u32 BE，范围 **151,555–155,731（0x25003–0x26053）**，逐支递增、无重复，
是适马的内部流水号，**与焦距无关**。对比松下：`0x20` 直接就是焦距码（`20 60` = 20-60mm）。
这条差异说明：机身侧解析 `.plf` 时，型号校验逻辑一定按厂商分支处理，
`lgn_plfupdate.c` 里不可能只有一套 ID 规则。

`0x18` 字段分三簇，与段数强相关：

| 值 | 支数 | 段数 |
|---|---|---|
| 59403 / 59404 | 2 | 4 段 |
| 59650–59657 | 49 | 2 段 |
| 59905 / 59910 | 2 | 4 段（100-400、150-600） |

## 5. 符号与代码可执行性

- **52 支 `*_TSK` 计数全为 0** → 适马固件没有松下那种 RTOS 对象名，全部 strip 或任务模型不同。
- `bx lr`（Thumb 返回）计数分两类：
  - **27 支 511–512 处** → 代码段明文、可反汇编（多为较老/单反改口系列）
  - **25 支 ≤10 处** → 代码段疑似压缩/加密（几乎全是较新的 DG DN）
  最极端：`A0060131`（18-50 F2.8 DC DN）只有 3 处 `bx lr`，高熵块 11 个。
- 高熵 4 KiB 块数量 1–49，最高的是长焦与新款 DG DN。

**判定：适马用得越新的镜头，固件越偏向"压缩代码 + 无符号"，逆向难度高于松下带符号的 8 支。**

## 6. 与松下的对照（对 AF 研究直接有用）

| 维度 | Panasonic | Sigma |
|---|---|---|
| 容器 | `.plf` 3 段 | `.plf` 2/4 段 |
| 段内标记 `PSLFDH/HDFLSP` | 有 | **无** |
| RTOS 任务 | 9 个具名任务 | 0（不可见） |
| 双曝光任务 | `EXP1_TSK`/`EXP2_TSK` | 不可见（可能无 DFD，纯 PDAF） |
| 型号校验 | 焦距码 | 流水号 |
| 可反汇编性 | 8 支带符号 | 27 支明文 / 25 支压缩 |

**关键推断**：适马 L 卡口镜头在 S5M2 上主要靠 **PDAF**（机身相位检测）工作，
不参与 DFD 双曝光。这解释了实测中"适马 DG DN 镜头在 S5M2 上 AFC 表现与松下原厂不同"
这一常见现象——不是适马固件差，而是它在机身 AF 决策里根本是另一条分支。
