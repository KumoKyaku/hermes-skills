---
name: edge-browser-control
description: "Control Microsoft Edge browser via Playwright or Edge DevTools Protocol (CDP). Navigate, click, type, extract content, take screenshots."
version: 1.0.0
author: Hermes Agent (适用于云却)
platforms: [windows]
metadata:
  hermes:
    tags: [edge, browser, automation, playwright, cdp, windows]
---

# Edge Browser Control

控制 Microsoft Edge 浏览器进行自动化操作：打开网页、点击、输入、截图、提取内容。

## 核心原则

### ⚠️ 必须用用户的真实 Edge 配置

**绝对不要**用临时 `--user-data-dir=...Temp\` 启动 Edge！那样会创建一个空白的独立配置：
- ❌ 没有用户的登录态、Cookie、密码、收藏夹
- ❌ 用户会说"为什么用的是独立的Edge？我的个人信息呢？"
- ✅ **必须用用户真实的 `%LOCALAPPDATA%\Microsoft\Edge\User Data` 目录**

### 推荐方式：Playwright + channel="msedge"（自动用真实配置）

Playwright 的 `channel="msedge"` + `launch()` 是唯一可靠的方式：
- 自动使用已安装的 Edge 和用户的真实 Profile
- 无需手动指定 `--user-data-dir`
- 不会出现 Profile 锁冲突
- 浏览器保持打开，用户可继续使用

CDP 远程调试方式（`--remote-debugging-port`）只适合没有用户数据的自动化场景。

## 安装依赖

国内网络环境下，PyPI 可能被墙，用清华镜像源加速：

```bash
# 方式一：uv（推荐，更快）
uv pip install playwright

# 方式二：pip + 清华镜像
pip install playwright \
  -i https://pypi.tuna.tsinghua.edu.cn/simple \
  --trusted-host pypi.tuna.tsinghua.edu.cn
```

> `playwright` 库本身没有 `__version__` 属性，验证安装用 `import playwright; print(type(playwright))`。

## 方式一：Playwright channel="msedge"（推荐 ✅ — 用用户真实配置）

```python
from playwright.sync_api import sync_playwright
import time

with sync_playwright() as pw:
    # channel="msedge" 自动使用用户真实的 Edge 配置
    browser = pw.chromium.launch(
        channel="msedge",
        headless=False,
        args=["--start-maximized"]
    )
    
    page = browser.new_page()
    
    # 导航
    page.goto("https://www.baidu.com", wait_until="networkidle")
    time.sleep(2)
    
    # 用户已登录的网站也能用（Cookie 来自真实配置）
    print(page.title())              # 页面标题
    cookies = page.context.cookies()
    print(f"Cookie 数量: {len(cookies)}")  # >0 = 已加载用户配置
    
    # 截图
    page.screenshot(path="screenshot.png")
    
    # ❗ 不要调用 browser.close()，让用户继续使用浏览器
```

## 方式二：CDP 远程调试（适合无状态的自动化场景）

当不需要用户个人配置时（如爬虫、CI 测试），可以用 CDP + 临时目录。

### 在 git-bash 中的注意事项

Windows 的 git-bash/MSYS 环境下，`taskkill /F` 会把 `/F` 解释为文件系统路径。**必须用双斜杠**：

```bash
# ✅ 正确（git-bash）
taskkill //F //IM "msedge.exe"

# ❌ 错误（git-bash）
taskkill /F /IM "msedge.exe"  # /F 被解释为路径
```

完整的 CDP 启动 + 连接流程：

```python
import subprocess, time, requests, os

# 1. 关掉所有 Edge（注意 git-bash 下用 //F）
subprocess.run("taskkill //F //IM msedge.exe", shell=True, capture_output=True)
time.sleep(2)

# 2. 用真实配置 + 调试端口启动
edge_path = "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe"
user_data = os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Edge\User Data")

proc = subprocess.Popen([
    edge_path,
    "--remote-debugging-port=9222",
    f"--user-data-dir={user_data}",  # 用真实配置，不用 Temp
    "https://www.baidu.com"
], shell=True)
time.sleep(4)

# 3. 连接
resp = requests.get("http://localhost:9222/json/version")
print(resp.json()["Browser"])
```

> ⚠️ 注意：强杀 Edge 后立即重启，Edge 可能会执行"会话恢复"并忽略 `--remote-debugging-port` 参数。如果调试端口没有启动，改用方式一（Playwright channel）。

### 常用 Playwright 操作

```python
# 导航
page.goto("https://example.com", wait_until="networkidle")

# 等待元素
page.wait_for_selector(".selector", timeout=10000)

# 点击
page.click("button#submit")
page.click("text=登录")  # 按文本

# 输入
page.fill("input#username", "myuser")
page.type("input#password", "mypassword", delay=100)  # 模拟真人输入

# 提取
page.text_content("h1")      # 单个元素文本
page.inner_text(".result")   # 元素内部文本
page.get_attribute("img", "src")  # 属性值

# 截图
page.screenshot(path="fullpage.png", full_page=True)

# 执行 JS
result = page.evaluate("document.title")

# 处理弹窗
page.on("dialog", lambda dialog: dialog.accept())

# 获取 cookies
cookies = page.context.cookies()
```

## 关于会话恢复

### 方式一：快捷键（Playwright 已打开时）

```python
page.keyboard.press("Control+Shift+t")  # 恢复最近关闭的标签页
```

### 方式二：--restore-last-session（CDP 方式专用）

```python
subprocess.Popen([
    edge_path,
    "--restore-last-session",
    "--remote-debugging-port=9222"
], shell=True)
```

### ⚠️ 强杀 Edge 的后果

用 `taskkill //F` 强杀 Edge 会清空 `Current Session` 文件，**无法恢复之前打开的标签页**。

**正确做法：**
- 操作前问用户是否允许关浏览器
- 或用 Playwright 开新实例，不动已有的 Edge

## 常见场景

### 场景1：打开特定网页并截图
```python
# 启动 Edge → 导航 → 等待加载 → 截图 → 关闭
```

### 场景2：自动登录网站
```python
# 导航到登录页 → 填写用户名密码 → 点击登录 → 等待跳转 → 验证登录状态
```

### 场景3：提取页面数据
```python
# 打开列表页 → 翻页 → 提取每项内容 → 保存为 JSON/CSV
```

## 附：脚本和参考文件

- `scripts/launch_edge.py` — 一键启动 Edge 并连接真实配置。直接运行：`python skills/.../scripts/launch_edge.py https://example.com`
- `scripts/send_qq_msg.py` — 通过 QQ Bot API 发送消息的示例脚本
- `references/collection-site-scraping.md` — 合集类网站爬取最佳实践（反爬策略、磁力链提取、本地对比）
- `references/mediawiki-cloudflare-bypass.md` — MediaWiki API callback 绕过 Cloudflare 获取页面数据（萌娘百科等）
- `references/qq-bot-api.md` — QQ Bot API 调用细节（Token 获取、消息发送格式）

## 注意

1. **国内网络环境**：Google 相关 CDN 可能被屏蔽，优先使用国内站点
2. **Edge 位置**：通常在 `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`
3. **端口冲突**：如果 9222 被占用，换用其他端口
4. **git-bash 下 taskkill**：必须用 `taskkill //F //IM "msedge.exe"`（双斜杠），单斜杠 `/F` 会被 git-bash 解释为文件路径
5. **⚠️ 永远用真实 Profile 不要用 Temp 目录**：用 `--user-data-dir=...Temp\` 会创建空白配置，没有用户的登录态。必须用 `%LOCALAPPDATA%\Microsoft\Edge\User Data`
6. **强杀 Edge 后的会话恢复**：`taskkill //F` 后 Edge 没有正常关闭，下次启动会触发"会话恢复"，可能忽略 `--remote-debugging-port`。如果 CDP 端口没启动，换 Playwright channel="msedge" 方式
7. **不要关闭用户浏览器**：用 Playwright `launch()` 启动后，**不要调用 `browser.close()`**，这样用户能继续使用打开的浏览器
8. **playwright 无 `__version__`**：验证安装用 `import playwright; print(type(playwright))`
9. **复杂脚本用文件，不要用 `python -c`**：git-bash 下 `python -c` + 多行脚本会因为转义问题报错。一律写入 `.py` 文件后用 `python path/to/file.py` 执行
