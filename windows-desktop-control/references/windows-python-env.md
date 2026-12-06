# Windows Python 环境说明

## Hermes Venv 位置
```
C:\Users\<user>\AppData\Local\hermes\hermes-agent\venv\Scripts\python.exe
```

默认的 `python` 命令指向这个路径。

## 安装依赖的正确方式

### ✅ uv（推荐）
```bash
uv pip install 包名
```
uv 自动安装到当前激活的 Python 环境（即 Hermes venv）。

### ✅ pip 带清华镜像
```bash
pip install 包名 \
  -i https://pypi.tuna.tsinghua.edu.cn/simple \
  --trusted-host pypi.tuna.tsinghua.edu.cn
```

### ❌ 错误方式
```bash
pip install --break-system-packages 包名  # 装到系统 Python，Hermes 用不了
```

## 验证安装
```python
import 包名
print(包名.__version__)  # 大部分包支持
# Playwright 没有 __version__，用 print(type(playwright))
```

## 常见包
| 包 | 用途 |
|---|------|
| `pyautogui` | 鼠标/键盘自动化 |
| `pygetwindow` | 窗口管理 |
| `pyperclip` | 剪贴板操作 |
| `pillow` | 图像处理 |
| `playwright` | 浏览器自动化 |
| `websocket-client` | WebSocket 连接（CDP 调试用） |
| `pygount` | 代码行数统计 |
| `pyfiglet` | ASCII 艺术字 |
