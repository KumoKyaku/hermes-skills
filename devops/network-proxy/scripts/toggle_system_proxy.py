#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Windows 系统代理开关（走 mihomo 的 mixed-port）。

只改当前用户（HKCU）的 Internet Settings，不需要管理员权限，也不碰 HKLM。

为什么要单独一个脚本：
  系统代理不是"全局代理"，它只影响遵循 WinINET/WinHTTP 设置的程序（浏览器、Office、
  大部分桌面应用）。好处是国内流量仍然命中 clash 的 GEOSITE,CN → DIRECT 规则直连，
  不消耗套餐；只有真正境外的域名才进节点。

用法：
  python scripts/toggle_system_proxy.py --on
  python scripts/toggle_system_proxy.py --off
  python scripts/toggle_system_proxy.py --status
"""

import argparse
import ctypes
import os
import sys
import tempfile

sys.pycache_prefix = os.environ.get("SKILL_PYCACHE_PREFIX") or os.path.join(
    tempfile.gettempdir(), "SkillPyCache"
)

from v2free_update import load_config  # noqa: E402

# 内网与本机地址一律绕过代理，否则访问路由器后台、局域网共享会绕远路甚至失败
BYPASS = ";".join(
    [
        "localhost",
        "127.*",
        "10.*",
        "172.16.*",
        "172.17.*",
        "172.18.*",
        "172.19.*",
        "172.2*",
        "172.30.*",
        "172.31.*",
        "192.168.*",
        "*.local",
        "<local>",
    ]
)

INTERNET_OPTION_REFRESH = 37
INTERNET_OPTION_SETTINGS_CHANGED = 39


def notify_windows() -> None:
    """通知 WinINET 配置已变，让已运行的程序立刻感知（否则要等程序重启）。"""
    try:
        wininet = ctypes.windll.Wininet
        wininet.InternetSetOptionW(0, INTERNET_OPTION_SETTINGS_CHANGED, 0, 0)
        wininet.InternetSetOptionW(0, INTERNET_OPTION_REFRESH, 0, 0)
    except Exception:
        pass


def key():
    import winreg
    return winreg.OpenKey(
        winreg.HKEY_CURRENT_USER,
        r"Software\Microsoft\Windows\CurrentVersion\Internet Settings",
        0,
        winreg.KEY_READ | winreg.KEY_WRITE,
    )


def set_enabled(enabled: bool, server: str) -> None:
    import winreg

    with key() as k:
        winreg.SetValueEx(k, "ProxyEnable", 0, winreg.REG_DWORD, 1 if enabled else 0)
        if enabled:
            winreg.SetValueEx(k, "ProxyServer", 0, winreg.REG_SZ, server)
            winreg.SetValueEx(k, "ProxyOverride", 0, winreg.REG_SZ, BYPASS)
    notify_windows()


def read_state() -> dict:
    import winreg

    state = {}
    with key() as k:
        for name in ("ProxyEnable", "ProxyServer", "ProxyOverride", "AutoConfigURL"):
            try:
                state[name] = winreg.QueryValueEx(k, name)[0]
            except FileNotFoundError:
                state[name] = None
    return state


def main() -> None:
    parser = argparse.ArgumentParser(description="Windows 系统代理开关")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--on", action="store_true")
    group.add_argument("--off", action="store_true")
    group.add_argument("--status", action="store_true")
    args = parser.parse_args()

    if os.name != "nt":
        sys.exit("这个脚本只处理 Windows 系统代理")

    cfg = load_config()
    server = "127.0.0.1:{}".format(cfg.get("mixed_port") or 7890)

    if args.status:
        state = read_state()
        on = bool(state.get("ProxyEnable"))
        print(f"系统代理：{'开启' if on else '关闭'}")
        print(f"服务器：{state.get('ProxyServer')}")
        if on and state.get("ProxyServer") != server:
            print(f"⚠️ 当前指向的不是 mihomo（期望 {server}）")
        print(f"绕过列表：{(state.get('ProxyOverride') or '')[:80]}…")
        return

    set_enabled(args.on, server)
    if args.on:
        print(f"✓ 已开启系统代理 → {server}")
        print("  国内站点仍然直连（clash 规则 GEOSITE,CN → DIRECT），不消耗套餐流量")
    else:
        print("✓ 已关闭系统代理")


if __name__ == "__main__":
    main()
