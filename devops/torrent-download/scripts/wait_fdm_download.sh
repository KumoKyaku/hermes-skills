#!/bin/bash
# wait_fdm_download.sh — 监控 FDM 下载完成
# 用法: bash wait_fdm_download.sh "<目标目录>" [超时分钟=150]
# 配 terminal(background=true, notify_on_complete=true) 使用:
#   完成 → stdout 输出 "=== DOWNLOAD COMPLETE ===" + 文件清单（通知送达）
#   超时 → 输出 "=== TIMEOUT ===" + exit 1（通知送达，可检查是否还在下）
# 原理: FDM 下载中的文件带 .fdmdownload 后缀，完成后后缀消失
DIR="${1:?用法: wait_fdm_download.sh <目标目录> [超时分钟]}"
TIMEOUT="${2:-150}"

for i in $(seq 1 "$TIMEOUT"); do
  if [ -z "$(find "$DIR" -name '*.fdmdownload' 2>/dev/null)" ]; then
    echo "=== DOWNLOAD COMPLETE ==="
    ls -la "$DIR"
    du -sh "$DIR"
    exit 0
  fi
  size=$(du -sh "$DIR" 2>/dev/null | cut -f1)
  echo "[$i] downloading... $size"
  sleep 60
done

echo "=== TIMEOUT after ${TIMEOUT} min ==="
ls -la "$DIR"
exit 1
