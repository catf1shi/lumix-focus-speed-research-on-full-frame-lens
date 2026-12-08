# firmware/ 目录索引

固件一律按 **`<brand>/<model>/<file>`** 存放，未做任何修改（原始官方发布包）。

```
firmware/
├── panasonic/          17 支，V2.0，官方 zip + 解包后的 .plf 各一份
│   ├── S-E100/         S-E100V020.zip + 4013V020.plf
│   ├── S-E2470/
│   ├── S-E70200/
│   ├── S-R1428/
│   ├── S-R1635/
│   ├── S-R1840/
│   ├── S-R2060/
│   ├── S-R24105/
│   ├── S-R28200/
│   ├── S-R70200/
│   ├── S-R70300/
│   ├── S-S18/
│   ├── S-S24/
│   ├── S-S35/
│   ├── S-S50/
│   ├── S-S85/
│   └── S-X50/
├── sigma/              52 个唯一 .plf，按型号（系列_焦距_光圈_后缀）
│   ├── Art_105mm_F1_4_DG_HSM/
│   ├── Art_105mm_F2_8_DG_DN_MACRO/
│   ├── Art_135mm_F1_4_DG/
│   ├── Art_135mm_F1_8_DG_HSM/
│   ├── Art_14_24mm_F2_8_DG_DN/
│   ├── …（完整列表见 ../data/firmware_tree.txt）
│   ├── Contemporary_…/
│   └── Sports_…/
├── leica/              SL-Lenses/SLLens12.plf（全系合包，44 段 / 17 型号）
├── samyang/            AF_35-150mm_F2-2_8/（7801V360.plf + 官方原始 zip）
└── viltrox/            README（固件直链未取到，仅见 PC 客户端）
```

说明：

- 松下 zip 内的 `.plf` 文件名是 **4 位型号码 + 版本**（如 `4013V020.plf`），
  与该文件 `0x20` 处的 BE u32 型号 ID 完全一致（`4013`）。
- 适马 `.plf` 文件名是 **S/A + 型号流水 + 版本**（如 `S0090121.plf`）：
  `S0090` = 内部型号、`121` = 版本 1.21 的变体写法；其 `0x20` 处是另一套流水号
  `0x25003–0x26053`，与文件名不对应。
- 多个适马型号共用同一固件时会各存一份（如 `45mm F2.8 DG DN` 与 `45mm F2.8 DG`
  共用 `S0030170.plf`），便于按型号直接取用。

结构化清单：

- `../data/firmware_tree.csv` — 95 行，`brand, model, file, bytes, plf`
- `../data/firmware_tree.txt` — 人读版目录树
- `../data/panasonic_inventory.csv` — 松下的段/任务/熵统计
- `../data/sigma_probe.csv` — 适马的同样统计
- `../data/sigma_index.json` — 适马 61 条型号 → 固件文件映射（含详情页 URL）
