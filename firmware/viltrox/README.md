# Viltrox（唯卓仕）

**结论：Viltrox 也在 L 卡口联盟的 `.plf` 容器里，但它用的是第五种方言 —— 厂商字节 `06 07`，且数据区加密。**

## 1. L 卡口固件清单（站内共 6 支，2026-12 核）

| 型号 | 最新版本 | 站点条目 | SD 卡 `.plf` |
|---|---|---|---|
| AF 16mm F1.8 L | V2.0 | newsinfo/8946704 | ✅ 已入库 `AF16mm_F18_L/V0220200.plf` |
| AF 14mm F4.0 Air L | V1.3 | newsinfo/9252881 | ❌ 仅 PC 客户端（留空 `AF_14mm_F4.0_Air_L/`） |
| AF 20mm F2.8 Air L | V1.3 | newsinfo/9252833 | ❌ 仅 PC 客户端（留空 `AF_20mm_F2.8_Air_L/`） |
| AF 28mm F4.5 L | V1.3 | newsinfo/9252686 | ❌ 仅 PC 客户端（留空 `AF_28mm_F4.5_L_Chip/`） |
| AF 40mm F2.5 Air L | V1.2 | newsinfo/9252848 | ❌ 仅 PC 客户端（留空 `AF_40mm_F2.5_Air_L/`） |
| AF 50mm F2.0 Air L | V1.4 | newsinfo/9252873 | ❌ 仅 PC 客户端（留空 `AF_50mm_F2.0_Air_L/`） |

其余 5 支的详情页只挂“点击跳转下载页面” → `newsinfo/7742237`（Viltrox Lens 电脑客户端 V1.1.5，Windows `.exe` / macOS `.dmg`），页面上没有 `filedownload` 固件直链。要拿这 5 支只能运行客户端抓包，或在客户端安装目录里找缓存。

## 2. 站点抓取（可复现）

- 固件列表：`https://www.viltrox.com.cn/NewsInfoCategory?categoryId=282286`。分页是 `javascript:void(0)` 的 AJAX 翻页，**只能逐页点“下一页”**；手动加 `PageInfoId` 参数会被服务端拒绝。共 6 页 44 条，其中 L 卡口 6 条。
- 下载入口：`https://www.viltrox.com.cn/newsinfo/<id>.html` → “点击下载固件” → `/filedownload/<fileid>`。
- `/filedownload/<fileid>` 不是文件流，而是跳转到 `Customer/FileDownloadVerifyPass?fileid=<id>&type=img`，要求 **4 位图形验证码**：
  1. 验证码图在 `#vpic0`，真实地址 `https://www.viltrox.com.cn/FileUpload/Captcha?ran=<随机>`，与 cookie 会话绑定；
  2. 用同一会话下载该图，放大识别（本次实测 `1240`）；
  3. 输入后点“确定”，浏览器触发下载，得到 `V0220200.plf`（333,658 B）。
- 绕过浏览器直接 `Invoke-WebRequest` 访问 `filedownload/<id>` 只会拿到 9,909 B 的“文件下载”HTML 壳。

## 3. 文件结构（`V0220200.plf`）

```
head21   b'LENS-UPDATE-FILE-SOF:'          ← 同一容器
0x16     06 07                              ← 第五种厂商字节
0x18     59915                              ← 与徕卡相同（0xEA0B）
segments 2
model_id 169985
EOH      off 69        b'LENS-UPDATE-FILE-EOH:Viltrox'
EOH 后   'AF 16/1.8 L'  '20261123000000'    ← 型号串 + 14 位时间戳
bx_lr    5                                  ← 不可逆，数据区加密
段标记   PSLFDH / HDFLSP / PSLFDI / IDEFLSP 系全部为 0
```

字符串区全是 `JAkKOo` / `C_eQN4` / `uL{v<l` 这类伪随机 6 字节块 —— **数据区是密文，不是明文代码**。所以这支固件的能力字段（任务名、DFD/OIS 符号）全为空，不能据此判定硬件不存在。

## 4. 与其他四家的关系

- 与徕卡：`0x18` 常量相同（59915），说明联盟对“结构版本”字段有统一取值。
- 与适马/三阳：那两家是 `03 07`、2 段；Viltrox 是 `06 07`、2 段但数据区加密，EOH 后额外带厂商名。
- 与松下：松下 `02 07`、3 段、明文带 RTOS 符号；Viltrox 相反 —— 加密、无符号。

## 5. 未解的部分

- 5 支 Air L 固件只在客户端内，未提取。
- 加密算法未定：无明文符号、`bx_lr`=5、熵高，暂不能反汇编。


## 6. 公开下载渠道（2026-12 全部核过）

| 渠道 | 入口 | 验证码 | 结果 |
|---|---|---|---|
| 中文站 | `viltrox.com.cn/filedownload/<fileid>` → `Customer/FileDownloadVerifyPass` | 要 4 位图形验证码 | 拿到 `V0220200.plf` 333,658 B |
| 国际站 CDN | `cdn.shopify.com/s/files/1/0104/0380/7298/files/16L-Mount_Firmware.plf` | 不需要 | 同一文件 |

两文件 MD5 完全相同：`C6088549DAA3CE04795F92E018283CAE`。所以“验证码”只是防刷，不是加密分发。

国际站（`viltrox.com`）用 sitemap 全量扫过 182 个 pages，L 卡口只有两个产品页：
- `pages/af-16-1-8-l` —— 页面 Document Download 给 `16L-Mount_Firmware.plf` 直链
- `pages/af-85-1-8-l-fe` —— 只给 macOS 客户端，没有镜头固件包

CDN 命名规律是 `<焦距>L-Mount_Firmware.plf`，按此猜过 14L/20L/24L/28L/35L/40L/50L/85L/90L/135L 全部 404，
说明国际站只发布过 16mm 这一支 L 口固件。

其余 5 支 Air L（14/20/28/40/50）在中文站也确认没有 `filedownload` 引用、页面正文也没有“SD 卡升级”说明，
**只有电脑客户端**（`Viltrox Lens` v1.1.5，Windows `.exe` / macOS `.zip`）。

## 7. 结论

Viltrox 的 L 卡口镜头侧公开固件，全网只到 1 支（16mm F1.8 L）。想要其余 5 支只有两条路：
运行客户端（需插镜头）抓下载流量，或逆客户端取它的固件下载 API —— 后者不需要镜头，
但需要安装并分析客户端程序。


## 8. 电脑客户端逆查（2026-12）

官方 Windows 包：Google Drive `1e4LvqjZUAxrRjDA681s2CImcWH4I21qX`（页面 `pages/download-center-1` 的 Win 按钮），
28,933,707 B，**普通 ZIP**，内含 `Viltrox lens V1.1.5/`，Qt5（不是 Electron）。

主程序 `Viltrox Lens.exe`（3,196,608 B）里能直接读到的常量：

```
https://api.ly-lens.com/lylens/pc          ← API base
/v1/device/usb      ?sn=                   ← 按镜头 HID 序列号查
/v1/firmware/latest/version  ?model=       ← 按型号查最新版本
字段：code / data / vendor / model / nickname / img / dat / version / camera_version / content
U 盘模式文件名：/Fw.dat、/DeviceInformation.txt
版本号正则：^v(\d+)\.(\d+)(beta(\d+))?$ ，以 V / BETA 前缀区分正式与测试版
```

匿名实测结果：

| 请求 | 响应 |
|---|---|
| `GET /lylens/pc/v1/device/usb?sn=<任意>` | `{"code":9996,"msg":"参数异常"}`（sn 空时为 `msg:"sn"`） |
| `GET /lylens/pc/v1/firmware/latest/version?model=<任意>` | `{"code":500,"msg":"Cannot read properties of undefined (reading 'toUpperCase')"}` |
| `POST` 同路径 | 404（只开 GET） |
| `https://api.ly-lens.com/` | nginx 默认页 |

结论：这个分发后端是**按镜头身份鉴权**的 —— `sn` 必须是库里存在的真实镜头序列号，
`model` 也不是官网写的 “AF 16/1.8 L” 那种展示名。没有镜头就拿不到 SN，
所以客户端里那 5 支 Air L 的固件，靠“装客户端、不插镜头”这条路走不通。

`dat` / `content` 字段说明固件是以数据或地址形式下发的，一旦有真实 SN，单个请求即可取到对应 `.plf`。

## 9. 已知的边界

- L 卡口公开可得：**1 支**（16mm F1.8 L V2.0，两个渠道同一 MD5）。
- 其余 5 支：仅客户端，且接口要真实 SN。
- 因此“L 卡口全量”在 Viltrox 这一家只到 1/6，这个缺口是厂商设计决定的，不是抓取能力问题。
