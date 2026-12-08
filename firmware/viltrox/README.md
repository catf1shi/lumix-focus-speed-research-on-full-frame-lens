# Viltrox（唯卓仕）

**结论：Viltrox 也在 L 卡口联盟的 `.plf` 容器里，但它用的是第五种方言 —— 厂商字节 `06 07`，且数据区加密。**

## 1. L 卡口固件清单（站内共 6 支，2026-12 核）

| 型号 | 最新版本 | 站点条目 | SD 卡 `.plf` |
|---|---|---|---|
| AF 16mm F1.8 L | V2.0 | newsinfo/8946704 | ✅ 已入库 `AF16mm_F18_L/V0220200.plf` |
| AF 14mm F4.0 Air L | V1.3 | newsinfo/9252881 | ❌ 仅 PC 客户端 |
| AF 20mm F2.8 Air L | V1.3 | newsinfo/9252833 | ❌ 仅 PC 客户端 |
| AF 28mm F4.5 L | V1.3 | newsinfo/9252686 | ❌ 仅 PC 客户端 |
| AF 40mm F2.5 Air L | V1.2 | newsinfo/9252848 | ❌ 仅 PC 客户端 |
| AF 50mm F2.0 Air L | V1.4 | newsinfo/9252873 | ❌ 仅 PC 客户端 |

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
