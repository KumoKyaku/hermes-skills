---
name: windows-desktop-control
description: "Control Windows desktop via Python — mouse, keyboard, window management, screenshots, file dialogs. Uses pyautogui, pygetwindow, and pyperclip."
version: 1.0.0
author: Hermes Agent (适用于云却)
platforms: [windows]
metadata:
  hermes:
    tags: [windows, desktop, automation, mouse, keyboard, gui]
---

# Windows Desktop Control

通过 Python 控制 Windows 桌面：鼠标移动/点击、键盘输入、窗口管理、截图、文件对话框操作。

## 前置安装

### Python 依赖（Hermes venv 内）

默认的 `python` 指向 Hermes 的 venv（在 `hermes-agent/venv/Scripts/python.exe`），用 `uv` 安装：

```bash
uv pip install pyautogui pygetwindow pyperclip pillow
```

国内网络环境用清华镜像：

```bash
pip install pyautogui pygetwindow pyperclip pillow \
  -i https://pypi.tuna.tsinghua.edu.cn/simple \
  --trusted-host pypi.tuna.tsinghua.edu.cn
```

> **注意**：`pip install --break-system-packages` 会装到系统 Python，**不是** Hermes venv。始终用 `uv pip install` 或带 `--target` 参数确保装对地方。

## 基础操作

### 鼠标控制

```python
import pyautogui
import time

# 获取屏幕尺寸
width, height = pyautogui.size()
print(f"屏幕: {width}x{height}")

# 获取鼠标当前位置
x, y = pyautogui.position()
print(f"鼠标位置: ({x}, {y})")

# 移动鼠标（绝对位置）
pyautogui.moveTo(500, 500, duration=0.5)

# 移动鼠标（相对位置）
pyautogui.moveRel(100, 0, duration=0.3)

# 点击
pyautogui.click()           # 左键
pyautogui.click(500, 500)   # 移动到指定位置再点
pyautogui.doubleClick()     # 双击
pyautogui.rightClick()      # 右键
pyautogui.middleClick()     # 中键

# 拖拽
pyautogui.drag(200, 0, duration=1)  # 向右拖200px

# 滚动
pyautogui.scroll(-3)  # 向下滚动3格
pyautogui.scroll(3)   # 向上滚动3格
```

### 键盘控制

```python
import pyautogui

# 输入文字
pyautogui.write("Hello World", interval=0.1)  # 模拟真人打字

# 快捷键
pyautogui.hotkey("ctrl", "c")    # 复制
pyautogui.hotkey("ctrl", "v")    # 粘贴
pyautogui.hotkey("ctrl", "a")    # 全选
pyautogui.hotkey("alt", "f4")    # 关闭窗口
pyautogui.hotkey("win", "d")     # 显示桌面
pyautogui.hotkey("win", "r")     # 运行对话框

# 特殊按键
pyautogui.press("enter")
pyautogui.press("tab")
pyautogui.press("escape")

# 组合键
pyautogui.keyDown("shift")
pyautogui.write("hello")  # 输出 HELLO
pyautogui.keyUp("shift")
```

### 窗口管理

```python
import pygetwindow as gw

# 列出所有窗口
for win in gw.getAllTitles():
    if win.strip():
        print(win)

# 获取特定窗口
windows = gw.getWindowsWithTitle("记事本")
if windows:
    win = windows[0]
    
    # 激活窗口
    win.activate()
    time.sleep(0.5)
    
    # 移动和调整大小
    win.moveTo(100, 100)
    win.resizeTo(800, 600)
    
    # 最大化/最小化/还原
    win.maximize()
    win.minimize()
    win.restore()
    
    # 关闭窗口
    win.close()

# 获取窗口位置和大小
win = gw.getActiveWindow()
if win:
    print(f"标题: {win.title}")
    print(f"位置: left={win.left}, top={win.top}")
    print(f"大小: {win.width}x{win.height}")
```

### 截图与图像识别

#### 方式一：PowerShell（零依赖 — 推荐，无需安装任何 Python 包）

PowerShell 的 .NET 原生支持截屏，不需要 pyautogui 或 pillow：

```powershell
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$screen = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
$bitmap = New-Object System.Drawing.Bitmap $screen.Width, $screen.Height
$graphics = [System.Drawing.Graphics]::FromImage($bitmap)
$graphics.CopyFromScreen($screen.X, $screen.Y, 0, 0, $bitmap.Size)

$outputPath = "$env:TEMP\screenshot.png"
$bitmap.Save($outputPath, [System.Drawing.Imaging.ImageFormat]::Png)
$graphics.Dispose()
$bitmap.Dispose()

Write-Output "Saved to: $outputPath"
```

从 Hermes 调用（git-bash）：
```bash
powershell.exe -ExecutionPolicy Bypass -File "path/to/script.ps1"
```

**⚠ 注意：** 输出是 1920×1080 全屏截图。如果要在 Feishu 中发送截图，需要用 Feishu API 上传图片 → 发送消息（`send-notification` 技能中有完整流程），MEDIA: 语法在 Feishu 上可能不生效。

#### 方式二：pyautogui（需要安装 pyautogui + pillow）

```python
import pyautogui

# 全屏截图
screenshot = pyautogui.screenshot()
screenshot.save("fullscreen.png")

# 区域截图
region = pyautogui.screenshot(region=(0, 0, 500, 500))
region.save("region.png")

# 在屏幕上查找图像（需要先保存目标图片）
location = pyautogui.locateOnScreen("button.png", confidence=0.9)
if location:
    center = pyautogui.center(location)
    pyautogui.click(center)

# 等待图像出现
pyautogui.wait("button.png", timeout=10)

# 获取像素颜色
color = pyautogui.pixel(500, 500)
print(f"RGB: {color}")
```

### 剪贴板操作

```python
import pyperclip

# 写入剪贴板
pyperclip.copy("要复制的内容")

# 读取剪贴板
text = pyperclip.paste()
print(text)

# 配合快捷键粘贴
pyperclip.copy("粘贴内容")
pyautogui.hotkey("ctrl", "v")
```

## 常用场景

### 场景1：启动并操作 Edge 浏览器
```python
import subprocess
import pyautogui
import pygetwindow as gw
import time

# 启动 Edge
subprocess.Popen([
    "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
    "https://www.baidu.com"
], shell=True)
time.sleep(3)

# 获取 Edge 窗口并最大化
edge_windows = gw.getWindowsWithTitle("Edge")
if edge_windows:
    edge_windows[0].maximize()
    time.sleep(1)
    
    # 点击搜索框（需要根据实际位置调整）
    pyautogui.click(500, 200)  # 假设搜索框在这里
    pyautogui.write("搜索内容")
    pyautogui.press("enter")
```

### 场景2：打开文件对话框并选择文件
```python
import pyautogui
import time
import pyperclip

# 触发打开文件操作（如 Notepad 的 Ctrl+O）
pyautogui.hotkey("ctrl", "o")
time.sleep(1)

# 输入文件路径
pyperclip.copy("C:\\Users\\Sun47\\Desktop\\test.txt")
pyautogui.hotkey("ctrl", "v")
time.sleep(0.5)
pyautogui.press("enter")
```

### 场景3：完整的自动化流程
```python
# 1. 启动应用程序
# 2. 等待窗口出现
# 3. 点击/输入操作
# 4. 截图验证
# 5. 关闭窗口
```

### Free Download Manager (FDM) 集成

FDM 安装路径通常在 `D:\Program Files\Softdeluxe\Free Download Manager\fdm.exe`，可通过 `os.startfile` 启动并传递磁力链接：

```python
import subprocess

fdm = r"D:\Program Files\Softdeluxe\Free Download Manager\fdm.exe"

# 添加磁力链下载
subprocess.run(f'start "" "{fdm}" "magnet:?xt=urn:btih:HASH"', shell=True)
```

> FDM 支持命令行传 URL 或磁力链接。也可以用桌面快捷方式路径：`os.startfile(r"C:\Users\Public\Desktop\Free Download Manager.lnk")`

## 安全注意

> 💡 Python 环境详情见 `references/windows-python-env.md`

1. **不要用鼠标操作替换终端命令** — 能用命令行做的事不要用 GUI 自动化
2. **操作前先截图确认位置** — 不同屏幕分辨率下坐标不同
3. **加延时避免太快** — `time.sleep(0.5)` 让系统有时间响应
4. **失败处理** — 用 try/except 包住，避免脚本失控
5. **不要动关键系统 UI** — 操作你自己的应用，不要自动改系统设置
6. **让用户确认危险操作** — 截图、移动文件、删东西前先问用户
