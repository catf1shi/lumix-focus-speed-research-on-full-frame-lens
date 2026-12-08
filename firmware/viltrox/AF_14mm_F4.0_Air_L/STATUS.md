# AF 14mm F4.0 Air L —— 留空

**状态：无公开固件包（截至 2026-12）**

| 项 | 值 |
|---|---|
| 官方型号 | AF 14mm F4.0 Air L |
| 最新版本 | V1.3 |
| 中文站条目 | `www.viltrox.com.cn/newsInfoCategory 条目 newsinfo/9252881` |
| 国际站产品页 | `viltrox.com/products/af-14mm-f4-0-l` |
| SD 卡 `.plf` | 无 |
| 电脑客户端 | 有（Viltrox Lens v1.1.5，需插镜头读 SN 才能取固件） |

## 为什么留空

这支的官方详情页只有“点击跳转下载页面” → 电脑客户端页，正文没有“SD 卡固件升级”说明，
站内也搜不到 `filedownload` 引用。国际站同名产品页（1.6–1.9 MB）里 0 个固件文件链接。

后端的固件是按镜头 SN 授权的（`api.ly-lens.com/lylens/pc/v1/device/usb?sn=`），
没有实镜就读不到 SN，因此无法通过合法途径取得这支的固件。

## 留空目录的用途

目录留着是为了：
1. 让 `firmware/viltrox/` 的目录树与官方 L 卡口产品线一一对应，缺哪支一眼可见；
2. 一旦 Viltrox 以后放出 SD 包，直接把 `.plf` 放进这个目录并更新本文件即可，无需新建结构。
