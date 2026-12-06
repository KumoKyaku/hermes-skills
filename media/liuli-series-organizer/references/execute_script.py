#!/usr/bin/env python3
"""
琉璃神社 按系列整理 执行脚本 v2
位置: E:\SystemCacheInfo\琉璃神社\execute_series_v2.py

使用方法:
  cd /e/SystemCacheInfo/琉璃神社 && python execute_series_v2.py

功能:
  - 扫描所有年份/月份目录
  - 从文件名提取系列名（含 OVA/THE ANIMATION/标点归一）
  - 过滤单集作品
  - 扫描"前作"目录并去重
  - 创建系列目录 + 硬链接
  - 匹配海报/封面
  - 从月度简评提取系列简评

说明: 脚本存储在本地 E:\SystemCacheInfo\琉璃神社\execute_series_v2.py
      此引用文件仅为记录，实际执行以本地脚本为准
"""
