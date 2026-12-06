#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从 GitHub 官方 release 升级 mihomo（Clash.Meta）。

为什么需要这个脚本：
  mihomo 新增协议（anytls）和新传输（xhttp）只有较新版本才解析。
  订阅里出现新字段而本地二进制太旧时，mihomo 会直接启动失败。
  机场站点提供的"客户端"来源不明，一律不用，只认 GitHub 官方 release。

用法：
  python scripts/update_mihomo.py --check           # 只看有没有新版本
  python scripts/update_mihomo.py --proxy 127.0.0.1:7890   # 走本机代理下载并替换
"""

import argparse
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile

sys.pycache_prefix = os.environ.get("SKILL_PYCACHE_PREFIX") or os.path.join(
    tempfile.gettempdir(), "SkillPyCache"
)

from v2free_update import detect_mihomo, load_config  # noqa: E402  本地同目录模块

REPO = "MetaCubeX/mihomo"
API_LATEST = "https://api.github.com/repos/{}/releases/latest".format(REPO)


def build_opener(proxy: str):
    """proxy 形如 127.0.0.1:7890；为空则直连。"""
    if proxy:
        return urllib.request.build_opener(
            urllib.request.ProxyHandler({"http": "http://" + proxy, "https": "http://" + proxy})
        )
    return urllib.request.build_opener()


def current_version(binary: str) -> str:
    """读取本地 mihomo 版本号（形如 v1.19.21）。"""
    try:
        out = subprocess.run([binary, "-v"], capture_output=True, text=True, timeout=20).stdout
    except Exception:
        return ""
    parts = out.split()
    for token in parts:
        if token.startswith("v") and token[1:2].isdigit():
            return token
    return ""


def pick_asset(release: dict) -> dict:
    """挑 Windows amd64 资产。

    先要标准版（含 AVX 优化），只有拿不到标准版才回落到 compatible 版——
    直接按子串匹配会把 compatible 误当成标准版，两者性能不同。
    """
    assets = [a for a in (release.get("assets") or []) if a.get("name", "").endswith(".zip")]
    standard = [a for a in assets if "windows-amd64" in a["name"] and "compatible" not in a["name"]]
    compat = [a for a in assets if "windows-amd64-compatible" in a["name"]]
    for bucket in (standard, compat):
        if bucket:
            return bucket[0]
    sys.exit("发布页里没找到 windows-amd64 的 zip 资产，可能改名了，请人工确认")


def main() -> None:
    parser = argparse.ArgumentParser(description="升级 mihomo 二进制")
    parser.add_argument("--check", action="store_true", help="只检查版本，不下载")
    parser.add_argument("--proxy", default="", help="下载走这个 HTTP 代理，如 127.0.0.1:7890")
    parser.add_argument("--force", action="store_true", help="版本相同时仍然覆盖")
    parser.add_argument("--zip", default="", help="用已下载的 zip 安装，不联网（代理已停时用）")
    args = parser.parse_args()

    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    cfg = load_config()
    binary = detect_mihomo(cfg)
    if not os.path.isfile(binary):
        sys.exit(f"找不到 mihomo 可执行文件（配置 mihomo_path 或放到常见位置）：{binary}")

    local = current_version(binary)
    print(f"本地：{local or '未知'}  ->  {binary}")

    opener = build_opener(args.proxy)
    with opener.open(API_LATEST, timeout=30) as resp:
        release = json.loads(resp.read().decode("utf-8"))
    latest = (release.get("tag_name") or "").strip()
    print(f"最新：{latest}（发布 {release.get('published_at', '')[:10]}）")

    if latest and latest == local and not args.force:
        print("已是最新，退出。")
        return
    if args.check:
        return

    if args.zip:
        print(f"使用本地压缩包：{args.zip}")
        with open(args.zip, "rb") as fh:
            blob = fh.read()
    else:
        asset = pick_asset(release)
        print(f"下载：{asset['name']}（{asset['size'] // 1024} KB）")
        with opener.open(asset["browser_download_url"], timeout=300) as resp:
            blob = resp.read()

    # 解压到系统临时目录，不动技能目录
    with tempfile.TemporaryDirectory(prefix="mihomo_upd_") as tmp:
        with zipfile.ZipFile(io.BytesIO(blob)) as zf:
            zf.extractall(tmp)
        # 官方 zip 里的文件名带版本号（mihomo-windows-amd64-v1.19.34.exe），
        # 不能精确匹配 mihomo.exe；同时要排除 compatible 版，两者性能不同
        found = None
        for base, _dirs, files in os.walk(tmp):
            for name in sorted(files):
                low = name.lower()
                if not low.startswith("mihomo") or not low.endswith(".exe"):
                    continue
                if "compatible" in low:
                    continue
                found = os.path.join(base, name)
                break
            if found:
                break
        if not found:
            # 只有 compatible 版时回落，至少保证能启动
            for base, _dirs, files in os.walk(tmp):
                for name in sorted(files):
                    low = name.lower()
                    if low.startswith("mihomo") and low.endswith(".exe"):
                        found = os.path.join(base, name)
                        break
                if found:
                    break
        if not found:
            listing = os.listdir(tmp)
            sys.exit(f"压缩包里没有 mihomo 可执行文件，实际内容：{listing}")

        stamp = time.strftime("%Y%m%d_%H%M%S")
        backup = f"{binary}.bak.{stamp}"
        shutil.copy2(binary, backup)
        print(f"已备份旧版本：{backup}")

        # mihomo 正在运行时二进制被占用，Windows 无法覆盖
        try:
            shutil.copy2(found, binary)
        except PermissionError:
            keep = os.path.join(tempfile.gettempdir(), "mihomo_update.zip")
            with open(keep, "wb") as fh:
                fh.write(blob)
            sys.exit(
                "覆盖失败：mihomo 正在运行。压缩包已留存，停掉进程后执行：\n"
                f"  python scripts/update_mihomo.py --zip \"{keep}\""
            )
    print(f"✓ 已升级到 {current_version(binary) or latest}")


if __name__ == "__main__":
    main()