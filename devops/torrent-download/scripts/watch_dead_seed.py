#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""死种/死尾守望脚本（配合 cronjob_manage no_agent=True 使用）

用法：
    python watch_dead_seed.py <spec.json>

spec.json 示例：
{
  "name": "MIDV-770",
  "dest": "E:/SystemCacheInfo/Others/石川澪",
  "subdir": "MIDV-770",
  "threshold_kib": 700,
  "probe_seconds": 48,
  "torrents": [
    {"path": "C:/Users/Sun47/AppData/Local/Temp/x/alt.torrent",
     "size": 8755280576, "tag": "hhd800 8.1GiB"}
  ]
}

输出约定（no_agent 模式下 stdout 原样投递）：
  - 已完整         -> 通知一次 + 写 .done，此后永久静默
  - 探测到持续均速 -> 只提醒“补种了，要下吗”，不自动下载
  - 其它           -> 空输出（不打扰）
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ARIA = shutil.which("aria2c") or r"C:\Users\Sun47\AppData\Local\Microsoft\WinGet\Links\aria2c.exe"
PROBE_DIR = os.path.join(os.environ.get("TEMP", r"C:\Windows\Temp"), "dead_seed_probe")


def current_size(path):
    total = 0
    if os.path.isdir(path):
        for dp, dn, fns in os.walk(path):
            for f in fns:
                if f.lower().endswith((".mp4", ".mkv", ".avi", ".wmv")):
                    try:
                        total += os.path.getsize(os.path.join(dp, f))
                    except OSError:
                        pass
    return total


def probe(torrent, seconds):
    """跑一段 aria2c，返回 (最大瞬时 DL, 最后一个 DL 值) 单位 KiB/s"""
    os.makedirs(PROBE_DIR, exist_ok=True)
    out = ""
    try:
        p = subprocess.run(
            [ARIA, "--summary-interval=15", "--seed-time=0",
             "--file-allocation=none", "--max-connection-per-server=16",
             "--console-log-level=warn", "--dir=" + PROBE_DIR, torrent],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=seconds,
        )
        out = (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired as e:
        raw = e.stdout or b""
        out = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else (raw or "")
    except Exception:
        pass
    finally:
        for f in glob.glob(os.path.join(PROBE_DIR, "*")):
            try:
                if os.path.isfile(f):
                    os.remove(f)
            except OSError:
                pass

    vals = [float(n) * {"K": 1, "M": 1024, "G": 1024 * 1024}[u]
            for n, u in re.findall(r"DL:([0-9.]+)([KMG])iB", out)]
    if not vals:
        return 0.0, 0.0
    return max(vals), vals[-1]


def main():
    if len(sys.argv) < 2:
        sys.stderr.write("usage: watch_dead_seed.py <spec.json>\n")
        return
    with open(sys.argv[1], "r", encoding="utf-8") as f:
        spec = json.load(f)

    name = spec["name"]
    dest = spec["dest"]
    subdir = os.path.join(dest, spec.get("subdir", name))
    mark = os.path.join(subdir, ".done")
    threshold = float(spec.get("threshold_kib", 700))
    seconds = int(spec.get("probe_seconds", 48))

    if os.path.exists(mark):
        return

    size = current_size(subdir)
    for t in spec["torrents"]:
        if size >= t["size"] * 0.999:
            os.makedirs(subdir, exist_ok=True)
            with open(mark, "w", encoding="utf-8") as f:
                f.write(f"{time.ctime()} {t.get('tag', '')} {size}\n")
            print(f"\u2705 {name} 已经下好了：{size / 1024 ** 3:.2f} GiB"
                  f"（{t.get('tag', '')}）\n位置：{subdir}")
            return

    for t in spec["torrents"]:
        if not os.path.isfile(t["path"]):
            continue
        peak, last = probe(t["path"], seconds)
        # 只看最后一行（持续速度），避开元数据阶段的瞬时峰值
        if last >= threshold:
            print(f"\U0001f514 {name} 补种了！{t.get('tag', '')} 持续 {last / 1024:.1f} MiB/s"
                  f"（峰值 {peak / 1024:.1f}，阈值 {threshold / 1024:.1f}）\n"
                  f"要我现在下吗？回个「下」就行。")
            return


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        sys.stderr.write(f"watch_dead_seed error: {e}\n")
