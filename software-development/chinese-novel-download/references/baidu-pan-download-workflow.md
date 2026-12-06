# Baidu Pan Download Workflow (for Chinese novel TXT files)

This reference covers the complete workflow for downloading files from Baidu Pan
共享链接 using BaiduPCS-Go + Playwright Edge automation.

## Prerequisites

- BaiduPCS-Go: `winget install qjfoidnh.BaiduPCS-Go`
- Playwright with Edge support: `pip install playwright` in Hermes venv + `playwright install`
  - If `greenlet._greenlet` import error: reinstall greenlet (`pip install --force-reinstall greenlet`)
- User must have the 百度 App on their phone (for QR code scanning)
- **Use `python -u` flag** for unbuffered output in background processes

## The One-True Workflow

The browser lifecycle constraint is the hardest part. The browser that shows the QR
code MUST stay alive until the user scans it. Build a single long-lived script:

```python
from playwright.sync_api import sync_playwright
import time, subprocess, os

SHARE_URL = "https://pan.baidu.com/s/<share_id>"
EXTRACT_CODE = "<pwd>"
OUTPUT = "C:/Users/Sun47"

# Use a log file — background pipe may buffer stdout
LOG = os.path.join(OUTPUT, "baidu_watch.log")
def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%H:%M:%S')} {msg}\n")
        f.flush()

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="msedge", headless=False)
    page = browser.new_page()

    # CRITICAL: wait_until="domcontentloaded" not "networkidle"
    # passport.baidu.com has too many background requests that never settle
    page.goto("https://passport.baidu.com/v2/?login",
              wait_until="domcontentloaded", timeout=30000)
    time.sleep(5)  # Give JS time to render the QR code

    # QR code is an <img> element (not <canvas>)
    # Default view is QR code login — no tab switching needed
    page.screenshot(path=os.path.join(OUTPUT, "baidu_qr.png"))

    # Send MEDIA:<qr_path> to user, tell them "用手机百度APP扫这个二维码"
    # ⚠️ DO NOT kill Edge or exit the script after sending — browser must survive!

    # Poll for BDUSS cookie appearing in browser context
    for i in range(150):  # 5 minute timeout
        time.sleep(2)
        cookies = page.context.cookies()
        baidu_cookies = [c for c in cookies if 'baidu' in c.get('domain', '')]
        bduss = next((c['value'] for c in baidu_cookies if c['name'] == 'BDUSS'), '')
        stoken = next((c['value'] for c in baidu_cookies if c['name'] == 'STOKEN'), '')

        if bduss:
            log(f"Login detected! BDUSS={bduss[:15]}...")

            # Step 1: Login BaiduPCS-Go
            subprocess.run(["BaiduPCS-Go", "login", "-bduss", bduss, "-stoken", stoken])

            # Step 2: Transfer shared file to own pan
            r = subprocess.run(["BaiduPCS-Go", "transfer", SHARE_URL, EXTRACT_CODE],
                             capture_output=True, text=True, timeout=30)

            # ⚠️ Transfer may fail with "获取分享项元数据错误" — API limitation
            # If it fails, try using the browser to click "保存到网盘" instead,
            # then BaiduPCS-Go ls to find and download the file.

            # Step 3: Set download directory
            subprocess.run(["BaiduPCS-Go", "config", "set", "savedir", OUTPUT])

            # Step 4: Download
            subprocess.run(["BaiduPCS-Go", "download", "<filename>"])
            break

        if i % 15 == 0 and i > 0:
            log(f"Waiting... {i*2}s elapsed")

    # CRITICAL: Keep browser alive so context manager doesn't close it
    # The with block exiting will close the browser
    while True:
        time.sleep(60)
```

## ⚠️ Common Failure Modes (learned the hard way)

### 1. Browser exits before user scans (BIGGEST issue)
The `with sync_playwright() as pw:` context manager closes the browser on exit,
even without calling `browser.close()`. The QR code session is tied to that
specific browser tab. **SOLUTION: keep the script running with an infinite loop**
at the end (`while True: time.sleep(60)`).

### 2. taskkill destroys the session (causes user rage)
`taskkill //F //IM msedge.exe` kills ALL Edge instances including the one
waiting for QR login cookies. The user scans with their phone but there's no
browser to receive the callback. **NEVER kill Edge while a QR login is pending.**

### 3. Profile lock: two Playwright instances
Only one Playwright `channel='msedge'` instance can use a profile at a time.
**SOLUTION: do everything in ONE script** (launch, screenshot, poll, extract, download).
Do NOT try to open a browser, exit, then open another — the second will fail.

### 4. "下载" button on share page does NOT trigger login popup
Clicking the download button on a `pan.baidu.com/s/...` shared link without being
logged in does NOTHING — no popup, no redirect. You MUST use `passport.baidu.com/v2/?login`
directly for QR code login. The shared page itself cannot initiate a login flow.

### 5. transfer fails with "获取分享项元数据错误"
Even with valid BDUSS/STOKEN, `BaiduPCS-Go transfer` can fail. Possible causes:
- Account storage full
- API limitation or account type restriction
- Shared link format incompatibility
**Fallback**: Use Playwright to navigate to the shared URL, click "保存到网盘",
then use BaiduPCS-Go to download from the user's own pan.

### 6. Background process stdout not visible
Python buffers stdout in pipe mode (background=true). SOLUTIONS:
- Always use `python -u` flag for unbuffored output
- Write a log file with explicit `f.flush()` after each write
- Do NOT use `sys.stdout.reconfigure(line_buffering=True)` — crashes on some Windows Python builds

## Cookie Extraction (if QR code already scanned)

If the user has already scanned the QR code and the browser is still alive:

```python
cookies = page.context.cookies()
baidu_cookies = [c for c in cookies if 'baidu' in c.get('domain', '')]
bduss = next((c['value'] for c in baidu_cookies if c['name'] == 'BDUSS'), '')
stoken = next((c['value'] for c in baidu_cookies if c['name'] == 'STOKEN'), '')
```

If the browser was killed but the Edge profile might have the cookies persisted:
- Launch Playwright with `channel='msedge'` again
- Navigate to any Baidu page  
- Call `page.context.cookies()` and check for BDUSS/STOKEN
- If found, use them with BaiduPCS-Go
- **If not found, the session was lost** — the QR code login creates session cookies
  that do NOT survive browser restart. User must scan again.

**Check login status** — don't rely on finding the "登录" text element:
```python
# ❌ WRONG: baidu.com always has "登录" in the DOM even when logged in
has_login_btn = page.query_selector("text=登录")

# ✅ RIGHT: check for BDUSS cookie
has_bduss = any(c['name'] == 'BDUSS' for c in page.context.cookies())
```

## BaiduPCS-Go Commands Summary

```bash
# Install
winget install qjfoidnh.BaiduPCS-Go

# Login (after extracting BDUSS/STOKEN from browser)
BaiduPCS-Go login -bduss=<BDUSS> -stoken=<STOKEN>

# Login via cookies string
BaiduPCS-Go login -cookies="BDUSS=xxx; STOKEN=yyy; ..."

# Check login status
BaiduPCS-Go who

# Transfer shared file to own pan (required before download)
# ⚠️ May fail with "获取分享项元数据错误" — use browser fallback
BaiduPCS-Go transfer <share_url> <extract_code>

# List files in current directory  
# ⚠️ May fail with "file name is invalid" on some accounts
BaiduPCS-Go ls

# Search for file
BaiduPCS-Go search <filename>

# Set download directory
BaiduPCS-Go config set savedir C:/Users/Sun47

# Download file
BaiduPCS-Go download <filename>
```
