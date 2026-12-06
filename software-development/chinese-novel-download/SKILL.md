---
name: chinese-novel-download
description: Download full-text Chinese web novels as TXT from domestic sites — search, scrape, assemble.
version: 1.3.0
author: 阿库娅 💧
tags: [chinese, novel, txt, download, scraping, biquge, baidupan, baidupcs, qrcode]
---

# Chinese Novel Download

Download complete Chinese web novels as `.txt` files when primary download links are dead. Covers the full pipeline: finding the novel, locating working sources, scraping all chapters, and assembling into a single TXT file.

## Trigger

User asks for a specific `.txt` novel file (e.g. "帮我找神秘复苏.txt") or any "帮我下这本小说" type request.

## Workflow

### Phase 1: Find the novel

Start with **知轩藏书** — the best curated Chinese novel TXT site:

1. **Search zxcs.click** (国内可直接访问):
   ```bash
   curl -sL "https://www.zxcs.click/search/index/init.html?q=<URL-encoded书名>&modelid=0"
   ```
   Extract the book page URL (pattern: `https://www.zxcs.click/<category>/<id>.html`)

2. **Check download links** from the download page (`/download/<id>`):
   - `116pan.com` links — often dead (404)
   - `down.zxcs.info` links — domain often DNS-dead
   - AJAX endpoint: `https://www.zxcs.click/index/index/downAjax/id/<id>` returns the real download path

3. **If download links are dead**, document which ones and move to Phase 2.

### Phase 2: Exhaust direct download options (BEFORE scraping)

**User preference: don't ask, just do.** The user dislikes being asked questions. When the request is "下载 / 帮我找", just start working. If all options are truly exhausted and there's a fork (e.g. biquge scrape vs nothing), ask once concisely. See Phase 3 for the exact phrasing.

**Preferred source order: 爱下电子书(ixdzs8.com) → 百度知道 → 百度网盘 → zxcs.click → 书旗(参考) → biquge scrape(last).**

**CRITICAL: Do NOT start scraping yet.** The user will call you out for "一章一章爬" (scraping page by page). Scraping 1600+ pages takes 10-15 minutes and should be the absolute last resort.

0. **爱下电子书 ixdzs8.com — 最高优先级直链TXT源,先试它**: 书目页 `https://ixdzs8.com/read/<bookid>/` 的 `.n-btn` 区块有 `TXT下载` 直链 `https://down7.ixdzs8.com/<bookid>.zip`。无需网盘扫码、无需爬站,直接 ZIP 一步到位。注意:其 TXT 是 **GB18030 编码**(不是 UTF-8),章节标题前期用中文数字("第一章XXX")。完整流程见 `references/ixdzs-download.md`。

Try these in order:

1. **百度知道 → 百度网盘 links** — 百度知道 (zhidao.baidu.com) 经常有用户分享有效的百度网盘链接，这是最靠谱的直链来源：
   ```bash
   curl -sL "https://zhidao.baidu.com/search?word=<书名>+<作者>+txt+百度网盘"
   ```
   提取页面中的百度网盘 `pan.baidu.com/s/` 链接和提取码。下载前用 curl 验证链接是否仍有效（非"分享已被取消"）。

2. **百度网盘 links** — Search via 360搜索:
   ```bash
   "/c/Users/Sun47/.agent-browser/browsers/chrome-150.0.7871.46/chrome.exe" \
     --headless --disable-gpu --no-sandbox \
     --dump-dom "https://www.so.com/s?q=<书名>+<作者>+txt+下载"
   ```

3. **Check alternative domains on the same server** — If zxcs.info resolves (65.49.234.131), try accessing the download path via www.zxcs.click instead of the dead down.zxcs.info. The download AJAX at `https://www.zxcs.click/index/index/downAjax/id/<id>` returns the real download file path in JSON format. Try serving the download from the main domain.

4. **Bing search** (cn.bing.com) — Usually accessible from China without proxy. Try both book name and author name.

5. **Try direct IP access** — If a domain is DNS-dead but you know the server IP, try `curl -H "Host: dead.domain" http://<ip>/path/to/file`

6. **书旗网 (shuqi.com)** — Has "未删减版精校版" for many novels. Only for online reading (no TXT download), but useful as a **reference to describe chapter content quality** to the user.

### Phase 2.5: Baidu Pan download (best path for complete/proofread versions)

**When to use**: The user says "每章都不全" or wants a "校对版 / 全本无删节". Biquge scrapes produce abridged content; Baidu Pan links from 百度知道 are the best source for real complete versions.

**Important upfront**: 百度网盘 links require the user to scan a QR code with the 百度 app (or provide Baidu credentials). There is no fully automatic way — you always need user interaction at the login step. The user must be available to scan.

**Step 1: Validate the Baidu Pan link** — HTTP 200 不代表有效(失效分享页也返回 200),要抓页面内容判断:
```python
import urllib.request
html = urllib.request.urlopen("https://pan.baidu.com/s/<share_id>", timeout=15).read().decode('utf-8','ignore')
# '分享已被取消' = 失效; 页面含 '输入提取码' 或 '"server_filename"' = 有效
```
带 `?pwd=` 提取码参数的链接通常直接有效(URL 已带码)。

**Step 2: Install BaiduPCS-Go** (if not already installed)
```bash
winget install qjfoidnh.BaiduPCS-Go
```
Best open-source CLI tool for Baidu Pan from China. winget handles the GitHub download via CDN so no proxy needed.

**Step 3: Log in to Baidu — the QR code approach**

DO NOT use the share link page's download button — clicking it does NOT show a login popup. Instead, navigate directly to the Baidu passport login page:

```python
from playwright.sync_api import sync_playwright
import time

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="msedge", headless=False)
    page = browser.new_page()
    
    # ⚠️ CRITICAL: use wait_until="domcontentloaded", NOT "networkidle"
    # passport.baidu.com has too many background requests and networkidle times out
    page.goto("https://passport.baidu.com/v2/?login", wait_until="domcontentloaded", timeout=30000)
    time.sleep(5)  # Give JS time to render the QR code
    
    # The default view is QR code login — no need to switch tabs
    # QR code is an <img> element, NOT a <canvas>
    qr_img = page.query_selector("img[src*='qrcode']")
    qr_src = qr_img.get_attribute("src")  # https://passport.baidu.com/v2/api/qrcode?sign=...
    
    # Screenshot the QR code to send to user
    page.screenshot(path="pan_qr_code.png")
    # → Send MEDIA:/path/to/pan_qr_code.png to user
    # → Tell them: "用手机百度APP扫码登录"
    
    # After user scans: poll for the BDUSS cookie appearing
    for i in range(150):  # 5 min timeout
        time.sleep(2)
        cookies = page.context.cookies()
        has_bduss = any(c['name'] == 'BDUSS' for c in cookies if 'baidu' in c.get('domain', ''))
        if has_bduss:
            # 🎉 Login successful! Extract cookies
            bduss = next(c['value'] for c in cookies if c['name'] == 'BDUSS')
            stoken = next(c['value'] for c in cookies if c['name'] == 'STOKEN')
            cookie_str = "; ".join([f"{c['name']}={c['value']}" for c in cookies if 'baidu' in c.get('domain', '')])
            break
```

**Step 4: Transfer (转存) and download with BaiduPCS-Go**

Once you have BDUSS and STOKEN:

```python
import subprocess

# Login to BaiduPCS-Go
subprocess.run(["BaiduPCS-Go", "login", "-bduss", bduss, "-stoken", stoken])

# Transfer shared file to own pan (required before download)
subprocess.run(["BaiduPCS-Go", "transfer", "https://pan.baidu.com/s/<share_id>", "<extract_code>"])

# List files
subprocess.run(["BaiduPCS-Go", "ls"])

# Download
subprocess.run(["BaiduPCS-Go", "download", "<filename>"])
```

**Alternative: subprocess approach (more reliable than pty interactive login)**
```bash
# Write BDUSS/STOKEN to config manually for BaiduPCS-Go to use
BaiduPCS-Go login -cookies="BDUSS=xxx; STOKEN=yyy"
```

**Step 5: Verify and deliver**
- Compare file size against expectations: complete novel = 15-30MB for proofread version
- Check chapter count matches
- Random-spot-check chapter content quality (compare with 书旗网 preview)
- The file is now at the BaiduPCS-Go download directory (check `config savedir`)
- See `references/baidu-pan-download-workflow.md` for a complete runnable script with the browser lifecycle handled correctly

### Phase 3: Ask before scraping (only when ALL other paths exhausted)

**Only when ALL direct download and Baidu Pan options are exhausted**, explain to the user that:
- Direct download links are all dead and Baidu Pan links either expired or need credentials
- The only option left is to scrape chapter-by-chapter from a biquge site
- **⚠️ CRITICAL: must warn the user upfront** — "22biqu这类免费站的每章内容都是缩水版，比原版少很多内容。每章大概只有70-150行，真正的校对完整版每章要多2-3倍。你要下这个缩水版吗？还是我再帮你找找别的渠道？"
- Only if the user says yes, proceed to scraping. Document the warning delivered and the user's response.

**If the user agrees**, proceed to scraping.

### Phase 4: Scrape from biquge site

**Preferred biquge sites** (accessible from China without proxy):
- `22biqu.com` — pagination: `/biqu7034/` (1-200章), `/biqu7034/2/` (201-400), up to `/biqu7034/9/` (1601-1617)
- `maobz.com` — chapter list pages vary

**Chapter list pagination** (22biqu pattern):
```html
<select id="indexselect">
  <option value="/biqu7034/">1 - 200章</option>
  <option value="/biqu7034/2/">201 - 400章</option>
  <option value="/biqu7034/3/">401 - 600章</option>
  <option value="/biqu7034/4/">601 - 800章</option>
  <option value="/biqu7034/5/">801 - 1000章</option>
  <option value="/biqu7034/6/">1001 - 1200章</option>
  <option value="/biqu7034/7/">1201 - 1400章</option>
  <option value="/biqu7034/8/">1401 - 1600章</option>
  <option value="/biqu7034/9/">1601 - 1617章</option>
</select>
```

**Python scraping script** (use regex, not BeautifulSoup — faster):

```python
import requests, re, time, os, html

OUTPUT = r"C:\\Users\\Sun47\\<书名>.txt"
BASE = "https://www.22biqu.com/biqu7034"
HEADERS = {"User-Agent": "Mozilla/5.0"}
ses = requests.Session()
ses.headers.update(HEADERS)

# Step 1: Build URL map from ALL 9 pages
all_links = {}  # ch_num -> url
for page in range(1, 10):
    url = f'{BASE}' if page == 1 else f'{BASE}/{page}/'
    r = ses.get(url, timeout=20)
    r.encoding = 'utf-8'
    # CRITICAL: match chapter number in link TEXT, not URL:
    # Pages 1-7: /biqu7034/123.html → 第123章
    # Pages 8-9: /biqu7034/6850588.html → 第1599章 (hash ID!)
    links = re.findall(r'href="([^"]+)"[^>]*>.*?第(\d+)章', r.text)
    for link_url, ch_num in links:
        ch = int(ch_num)
        if ch not in all_links:
            if not link_url.startswith('http'):
                link_url = f'https://www.22biqu.com{link_url}' if link_url.startswith('/') else link_url
            all_links[ch] = link_url
    time.sleep(0.3)

print(f"Total chapters found: {len(all_links)}")

# Step 2: Download in chapter order with retries
with open(OUTPUT, 'w', encoding='utf-8') as f:
    f.write(f'{书名字}\n作者：{作者}\n来源：22biqu.com\n\n')

for ch_num in sorted(all_links.keys()):
    url = all_links[ch_num]
    text = None
    for attempt in range(3):
        try:
            r = ses.get(url, timeout=15)
            r.encoding = 'utf-8'
            for p in [
                r'<div id="content"[^>]*>(.*?)</div>',
                r'<div class="content"[^>]*>(.*?)</div>',
                r'<article[^>]*>(.*?)</article>',
            ]:
                m = re.search(p, r.text, re.DOTALL)
                if m:
                    text = m.group(1)
                    break
            if not text:
                m = re.search(r'<body[^>]*>(.*?)</body>', r.text, re.DOTALL)
                if m:
                    text = m.group(1)
            if text:
                break
        except:
            time.sleep(1)

    if text and len(text) >= 50:
        text = re.sub(r'<script[^>]*>.*?</script>', '', text, flags=re.DOTALL)
        text = re.sub(r'<br\s*/?>', '\n', text)
        text = re.sub(r'<p[^>]*>', '\n', text)
        text = re.sub(r'</p>', '\n', text)
        text = re.sub(r'<div[^>]*>', '\n', text)
        text = re.sub(r'</div>', '\n', text)
        text = re.sub(r'<[^>]+>', '', text)
        text = html.unescape(text)
        text = re.sub(r'\n{3,}', '\n\n', text)
        text = text.strip()
        with open(OUTPUT, 'a', encoding='utf-8') as f:
            f.write(f'\n第{ch_num}章\n{text}\n')

    time.sleep(0.5)

print(f"Done: {os.path.getsize(OUTPUT)/1024/1024:.1f}MB")
```

### Phase 5: Verify

- Check file size (8-12MB expected for biquge scrape, **15-30MB for a true complete/proofread version** — significant size difference = abridged content)
- Spot-check first, middle, and last chapter for natural endings (not cut off mid-sentence)
- **Content quality test**: pick a random middle chapter (e.g. #500) and compare its content length against the same chapter on 书旗网 (shuqi.com). If the file version is significantly shorter, it's abridged.
- **Character count vs byte count**: Python `len(content)/1024/1024` gives MiB of Unicode characters, NOT file bytes. For Chinese UTF-8 (3 bytes/char), multiply by ~3 to estimate actual file size. `read_file` tool reports actual file bytes correctly, not character count.
- ⚠️ 章节标题可能是中文数字(第一章XXX)与阿拉伯数字(第955章)混合——`第(\d+)章` 只匹配阿拉伯数字,会误报大量缺失;先解析标题格式再计数(见 Pitfall 24)
- Use precise regex to count chapters and find gaps:
  ```python
  import re
  with open(FILE_PATH, 'r', encoding='utf-8') as f:
      content = f.read()
  chs = set()
  for m in re.finditer(r'^第(\d+)章$', content, re.MULTILINE):
      chs.add(int(m.group(1)))
  missing = sorted(set(range(1, max(chs)+1)) - chs)
  print(f'Complete: {len(missing) == 0}, Missing: {missing[:20] if missing else 0}')
  ```
- The actual total chapters is typically ~1608 for a long novel, NOT the higher count from raw link dedup
- Check `tail -5` of the file for the novel's opening chapters (to verify chapter order)

## Critical Pitfalls

1. **⚠️ 22biqu 及同类笔趣阁站点有缩水章节（用户最常抱怨的问题）** — 这是最致命的坑！22biqu 这类免费小说聚合站每章只显示原版的**前半部分内容**，章节看起来完整但其实被截断了。用户发现后会说"每个章节都不全"。对比：
   - 22biqu版：每章约 70-150 行文本，文件总大小 ~8-9MB（1608章）
   - 校对完整版：每章内容多 2-3 倍，文件总大小 **15-30MB**（同章数）
   **检测方法**：随机抽查中间章节（如第500章）看结尾是否自然（不应该是戛然而止的半句话），或对比书旗网同名章节的预览长度。
   **解决方案**：不要在另一个笔趣阁站重新爬（结果一样）。应当转向百度知道 → 百度网盘链接，或 zxcs.click 的校对版。BaiduPCS-Go 可以下载百度网盘的分享文件。

2. **BaiduPCS-Go 需要用户扫码登录才能下载** — 没有完全自动化的方式。流程：用 Playwright 打开 `passport.baidu.com/v2/?login` → 自动显示QR码 → 截图发给用户 → 用户用百度APP扫描 → 监控到 BDUSS cookie 出现 → 用 BaiduPCS-Go 下载。
   **关键细节**：
   - ⚠️ 必须用 `wait_until="domcontentloaded"`（不是 `networkidle`），passport.baidu.com 的 background requests 太多，`networkidle` 会超时
   - 二维码是 `<img>` 标签，不是 `<canvas>`
   - 默认就是扫码登录页，不需要切换tab
   - 如果 Edge 浏览器已经登录了百度，可以用 Playwright 打开 pan.baidu.com 分享链接，检查是否有 `text=登录` 元素来判断登录状态

3. **BaiduPCS-Go 安装** — 用 `winget install qjfoidnh.BaiduPCS-Go` 即可安装，非常稳定。安装后生成 `BaiduPCS-Go` 命令（注意区分大小写）。

4. **百度网盘分享链接不需要登录也能看到文件列表** — 即使未登录，打开分享链接也能看到文件名和大小。但点击"下载"不会弹出登录框，而是静默失败。必须通过 `passport.baidu.com` 的QR码先登录。

5. **Background process print buffering** — Python buffers stdout when output goes to a pipe (background mode). print() output may not appear in process logs until the script flushes. Add `sys.stdout.flush()` after critical progress markers or run with `python -u` flag for unbuffered output.

6. **Scraping is the LAST resort, not the default** — User explicitly prefers "找下载链接直接下载" over "一章一章爬". ALWAYS exhaust direct download options first, and ask permission before scraping.

7. **Chapter ordering** — Biquge lists chapters newest-first on each page. Page 1 = newest (chapters 200→1), Page 9 = oldest (chapters 1617→1601). To get reading order: iterate pages from range(9, 0, -1) (old→new), and within each page `links.reverse()` to make them oldest-first. Test by checking if the file starts with 第1章.

8. **Encoding** — 笔趣阁系站点基本是 UTF-8,但 **爱下电子书(ixdzs8) 的 TXT 是 GB18030/GBK**!直接按 utf-8 读会 UnicodeDecodeError。先 `open(path,'rb').read()` 后依次试 `gb18030` → `utf-8` → `gbk` decode;交付用户前统一转成 UTF-8 写入主目录。

9. **Rate limiting** — Add delays between requests (0.3-0.5s). Faster rates may trigger empty responses. 22biqu.com is particularly sensitive.

10. **delegate_task vs. terminal background** — For scraping 1000+ chapters, `terminal(background=true, notify_on_complete=true)` is essential. delegate_task has a hard 50-iteration cap and will cut off long-running scrapes.

11. **`<select>` element may be missing or empty** — The `<select id="indexselect">` on 22biqu pages is often empty. Do NOT rely on it for page navigation or chapter counts. Count links directly from the `<a>` tags in the chapter list instead.

12. **User preference: deliver the file, not instructions** — The user wants the actual `.txt` file on their machine, not a list of "where to find it". When they say "发给我", they mean the file.

13. **Novel naming** — Chinese novels often have both a full title and abbreviated versions. Search with both. On zxcs, download file names use initials format (e.g. `smfs,fqxh.zip` = 神秘复苏,佛前献花).

14. **Chapter count mismatch** — The site's raw link count (e.g. 1713) may exceed the actual chapter count (e.g. 1608). Links on pages 8-9 include side stories labeled "番外". The correct total is the max chapter number from the `第\d+章` pattern in actual content, not the link count.

15. **File handle conflicts** — If a previous download was killed but still holds the file handle, use a different output filename to avoid write conflicts. Clean up stale Python processes with `taskkill //F //IM python.exe`.

16. **Biquge chapter URL format** — Each chapter has a numeric ID. First chapter may return "章节内容缺失" while later chapters work — skip empty ones and continue.

17. **BaiduPCS-Go browser lifecycle (高频翻车点)** — 百度网盘扫码登录要求浏览器保持存活。`with sync_playwright() as pw:` 退出会关闭浏览器，丢失二维码会话。不能先开一个脚本截图发二维码、退出、再开另一个监控——两个 Playwright 实例不能共用同一个 Edge profile（profile锁定）。全部流程必须在一个脚本里完成：打开浏览器→截图→监控→提取cookie→调用BaiduPCS-Go。详情见 references/baidu-pan-download-workflow.md。

18. **⚠️ NEVER taskkill Edge while QR login is in progress** — 这是最容易踩、用户最愤怒的坑。`taskkill //F //IM msedge.exe` 会杀死所有Edge实例，包括正在轮询百度服务器的那个标签页。用户用手机百度APP扫描后，服务器返回"登录成功"，但监听的那个浏览器已经死了，cookie没写盘就丢失了。用户需要重新扫码。**解决方案：除非脚本彻底完成或用户明确说不用了，绝对不要碰Edge进程。**

19. **Baidu共享页面的"下载"按钮不会弹出登录框** — 未登录状态下点下载按钮，什么都不会发生。没有弹窗、没有跳转。必须走 `passport.baidu.com/v2/?login` 的QR码登录流程，而不是点共享页面的下载按钮。

20. **BaiduPCS-Go transfer/`ls /` 可能失败** — 即使 BDUSS/STOKEN 有效，`transfer` 命令也可能返回"获取分享项元数据错误"，`ls /` 可能返回"file name is invalid"。这是百度API侧的问题（空间不足、账号限制等），不是凭据问题。如果 transfer 失败，必须回退到用 Playwright 浏览器手动操作（点"保存到网盘"按钮后刷新查看是否成功）。

21. **Playwright page.evaluate() 不能用 :has-text() 选择器** — `:has-text()` 是 Playwright 专有伪类，在 `page.evaluate()`（标准DOM API上下文）中无效。要用标准选择器：`document.querySelectorAll('a')` 遍历检查 `textContent`。

22. **passport.baidu.com 必须用 wait_until="domcontentloaded"** — 用 `"networkidle"` 会超时，因为登录页有大量 background requests 永远不会完全静止。等5秒让JS渲染出QR码即可。

23. **Background进程的Python stdout不可见时的调试方法** — 用 `python -u`（unbuffered模式）+ 写日志文件（`with open(LOG, "a") as f: f.write(...); f.flush()`）双重保障。不要用 `sys.stdout.reconfigure(line_buffering=True)`，在某些Windows Python构建上会报错。

24. **章节标题可能是中文数字** — 很多书前期章节写"第一章第三世"(中文数字),后期才变"第955章"(阿拉伯数字)。验证章节数时 `第(\d+)章` 只匹配阿拉伯数字,会误报大量"缺失章"。用 `第(.+?)章` + 中文数字→int 转换(十/百/千组合),或至少意识到两种格式并存再判断。缺个别章号(如617/860/932)往往是原站作者跳号,不是文件缺内容——看该章号前后上下文确认。

25. **直链大文件下载超时用断点续传** — curl 下载超时后,已下载部分会残留,用 `curl -sL -C - -o out.zip <url> --max-time 300` 续传(服务器支持 Accept-Ranges 时)。下载前先 `curl -sI <url>` 看 Content-Length 预估大小与是否支持断点。

26. **ixdzs 页面状态"连载中"不一定是未完结** — 爱下电子书对已完结但站内标记滞后的书也标"连载中"。看最新章节标题是否为"完本感言/完本公告"来判断,别因此跳过这个直链源。

## Verification

- [ ] Found working Baidu Pan link (百度知道) and completed the QR+download workflow; see references/baidu-pan-download-workflow.md
- [ ] Found the novel on zxcs.click
- [ ] Checked download links (may be dead — document which ones)
- [ ] Found working biquge mirror with complete chapters
- [ ] Scraped all chapters into single TXT
- [ ] File saved to user's home directory (~/神秘复苏.txt or similar)
- [ ] Verified file has content and proper encoding
- [ ] Confirmed with user that it's complete
