#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""安装/卸载 mihomo 开机自启（Windows 启动文件夹方式）。

为什么用启动文件夹而不是计划任务：
  计划任务（schtasks）启动的进程处于 Task Scheduler 的受限网络上下文，
  实测会出现「进程在但连不上外网」——QQ Bot 取 token 失败就是这么来的。
  启动文件夹里的脚本在用户登录会话内运行，网络栈正常。

常驻本身不消耗套餐流量：mihomo 只是一个本地端口，没有程序连它就不产生代理流量。
真正计费的只有命中"走节点"规则的连接。

用法：
  python scripts/install_autostart.py --on      # 安装
  python scripts/install_autostart.py --off     # 卸载
  python scripts/install_autostart.py --status  # 查看
"""

import argparse
import os
import sys
import tempfile

sys.pycache_prefix = os.environ.get("SKILL_PYCACHE_PREFIX") or os.path.join(
    tempfile.gettempdir(), "SkillPyCache"
)

from v2free_update import detect_mihomo, load_config, output_dir  # noqa: E402

ENTRY_NAME = "mihomo-autostart.vbs"


def startup_dir() -> str:
    """Windows 当前用户的启动文件夹。"""
    appdata = os.environ.get("APPDATA") or os.path.expanduser("~")
    return os.path.join(
        appdata, "Microsoft", "Windows", "Start Menu", "Programs", "Startup"
    )


def build_vbs(binary: str, workdir: str, config: str) -> str:
    """生成隐藏窗口启动的 VBS。

    用 VBS 而不是 .bat，是为了不闪黑框：Run(cmd, 0, False) 的 0 = 隐藏窗口。
    """
    cmd = f'"{binary}" -d "{workdir}" -f "{config}"'
    # VBScript 字符串里每个引号都要写成两个；漏了转义会得到 sh.Run ""C:\..."" 这种语法错误
    escaped = cmd.replace('"', '""')
    return (
        "' mihomo 开机自启（由 v2free-proxy 技能生成）\r\n"
        "Set sh = CreateObject(\"WScript.Shell\")\r\n"
        f'sh.Run "{escaped}", 0, False\r\n'
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="mihomo 开机自启开关")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--on", action="store_true")
    group.add_argument("--off", action="store_true")
    group.add_argument("--status", action="store_true")
    args = parser.parse_args()

    entry = os.path.join(startup_dir(), ENTRY_NAME)
    exists = os.path.isfile(entry)

    if args.status:
        print(f"启动项：{entry}")
        print("状态：" + ("已安装" if exists else "未安装"))
        if exists:
            print(open(entry, encoding="utf-8", errors="replace").read().strip())
        return

    if args.off:
        if exists:
            os.remove(entry)
            print("✓ 已移除开机自启")
        else:
            print("本来就是关闭状态")
        return

    cfg = load_config()
    binary = detect_mihomo(cfg)
    if not os.path.isfile(binary):
        sys.exit(f"找不到 mihomo：{binary}（在配置文件里设 mihomo_path）")
    workdir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(binary))))
    # 优先用配置目录同级的那份工作目录（放 GeoIP.dat / cache.db 的地方）
    candidate = os.path.join(os.path.expanduser("~"), "OneDrive", "翻墙")
    if os.path.isdir(candidate):
        workdir = candidate
    config = os.path.join(output_dir(cfg), "clash.yaml")
    if not os.path.isfile(config):
        sys.exit(f"配置文件不存在：{config}，先跑 update")

    os.makedirs(startup_dir(), exist_ok=True)
    # 必须写 UTF-16 LE + BOM：WSH 默认按 ANSI 解析脚本，
    # 路径里有中文（如 OneDrive\翻墙）时会变成乱码，报「系统找不到指定的文件」
    with open(entry, "wb") as fh:
        fh.write(b"\xff\xfe")
        fh.write(build_vbs(binary, workdir, config).encode("utf-16-le"))
    print("✓ 已安装开机自启")
    print(f"  启动项：{entry}")
    print(f"  mihomo：{binary}")
    print(f"  配置：{config}")
    print("  取消：python scripts/install_autostart.py --off")


if __name__ == "__main__":
    main()