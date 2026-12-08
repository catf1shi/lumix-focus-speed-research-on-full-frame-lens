LEICA — SL 镜头固件（合包）

来源
  https://leica-camera.com/en-US/downloads?field_media_document_topic=1074
  直链 https://leica-camera.com/sites/default/files/SLLens12.plf
  （页面为 Drupal，download_area 视图走 /en-int/views/ajax，静态链接直接从结果页 HTML 取即可）

文件
  SL-Lenses/SLLens12.plf   7,205,527 B   "Firmware SL Lenses" v12

结构
  0x00  LENS-UPDATE-FILE-SOF:  (与松下/适马/三阳同)
  0x16  01 07                 ← 徕卡专属方言
  0x18  ea 0b = 59915
  0x1e  2c 00 = 44 段          ← 全系合包，一包 44 条刷写条目
  EOH   0x867
  0x20  00 00 01 20 → 型号 0x12008
  代码  bx lr 4892 处、高熵块 115 → 明文、体量大，四家里最可反汇编

内置 17 个镜头名串：APO-SUMMICRON-SL / APO-VARIO-ELMARIT-SL / SUMMICRON-SL /
SUMMILUX-SL / VARIO-ELMAR-SL / VARIO-ELMARIT-SL 等。

意义
  徕卡是"一个包内按型号选段刷写"，与松下/适马/三阳的一镜一包不同。
  同一 .plf 容器能承载两种打包粒度，说明机身侧解析器必须支持段选择。
