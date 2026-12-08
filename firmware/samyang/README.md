SAMYANG — 三阳 L 卡口镜头固件

来源
  单篇资料页 https://samyangtechmall.com/article/资料室/7/<no>
  直链    https://samyangtechmall.com/exec/front/Board/download/?no=<no>&realname=<日期路径>.zip&filename=<名>.zip
  注意：主机必须用 samyangtechmall.com；换成 lksamyang.com 会 404。
  列表页 /article/资料室/7 返回 68 字节（需 JS 渲染），批量抓取未打通。

已收
  AF_35-150mm_F2-2_8/LAF35150F20_v360.zip  98,900 B
  AF_35-150mm_F2-2_8/7801V360.plf         163,692 B（zip 内唯一文件，"7801"=型号，"V360"=v3.60）

结构
  0x16  03 07      ← 与适马相同
  0x18  e9 04=59652 ← 与适马 S0090121 相同
  0x1e  02 00 = 2 段
  EOH   0x45
  0x20  00 00 02 78 = 0x27801（与适马 0x25003–0x26053 相邻区间）
  bx lr 441 处

结论
  三阳固件平台与适马同源，因此"纯 PDAF、不参与 DFD 双曝光"的推断同样适用。
