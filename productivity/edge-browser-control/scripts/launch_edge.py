#!/usr/bin/env python3
"""一键启动 Edge 并连接真实配置"""
import sys, time, os
from playwright.sync_api import sync_playwright

url = sys.argv[1] if len(sys.argv) > 1 else "https://www.baidu.com"

with sync_playwright() as pw:
    browser = pw.chromium.launch(
        channel="msedge",
        headless=False,
        args=["--start-maximized"]
    )
    
    page = browser.new_page()
    page.goto(url, wait_until="networkidle", timeout=30000)
    time.sleep(2)
    
    print(f"✅ Edge 已打开: {page.title()}")
    print(f"   Cookie: {len(page.context.cookies())} 个")
    print(f"   浏览器保持打开，请勿关闭此脚本")
    
    # 保持进程运行，浏览器不会关闭
    input("按 Enter 键关闭浏览器...")
