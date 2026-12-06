---
name: windows-content-download
description: Download files via BitTorrent/magnet, HTTP, and other methods on Windows — aria2c setup, proxy integration for GFW-blocked trackers, and default download location conventions.
version: 1.0.0
author: 阿库娅 💧
tags: [download, bittorrent, magnet, aria2c, jav, windows]
related_skills: [network-proxy, windows-software-install]
---

# Windows Content Download

Download files (torrents, magnets, direct HTTP) on a Windows system behind the GFW.

## ⚠️ 工具选择：FDM 优先

**用户明确要求：FDM 优先，不用 aria2c。**（2026-08 确认）

- **BT/磁力下载** → 一律用 **Free Download Manager**（`D:\Program Files\Softdeluxe\Free Download Manager\fdm.exe`，GUI，background 启动），详细流程见 `torrent-download` 技能
- aria2c 仅作最后手段，且失败会留 0 字节嵌套空壳 + `.aria2` 残留，下载后要清理验证
- 本技能与 `torrent-download` 内容有重叠；BT/磁力细节以 `torrent-download` 为准

## ⭐ 查资源页面（GFW 下的抓取优先级）

1. `web_extract`（云端后端抓取）——本机 curl / 本地浏览器直连被墙站点时报 `ERR_CONNECTION_RESET` 时，它通常能直接拿到页面。
2. 需要登录/交互时 → 先启 mihomo（`127.0.0.1:7890`）再用浏览器。
3. `web_extract` 偶尔返回 `Keyless Exa extract failed: Unrecognized MCP response shape` 或空 body，**原样重试一次**，不要据此断言页面不存在/站点挂了。
4. 同一站点不同镜像域名内容会滞后，月份/日期类事实**跨两个域名复核再回答**。

## Default Download Location

All downloaded content goes to `E:/SystemCacheInfo/Others/`.

## aria2c — BitTorrent & Magnet Downloads

### Installation

```bash
winget install aria2.aria2 --silent
```

Installs `aria2c` to `%LOCALAPPDATA%\Microsoft\WinGet\Links\aria2c` (on PATH after install).

### Basic Magnet Download

```bash
cd /e/SystemCacheInfo/Others
aria2c --seed-time=0 "magnet:?xt=urn:btih:HASH..."
```

`--seed-time=0` stops seeding immediately after download completes (user's preference — don't waste bandwidth/disk).

### With Proxy (trackers/peers behind GFW)

JAV torrents from sukebei.nyaa.si often have trackers behind the GFW. Use the mihomo proxy:

```bash
cd /e/SystemCacheInfo/Others
aria2c --seed-time=0 --all-proxy="http://127.0.0.1:7890" \
  --bt-tracker="udp://tracker.opentrackr.org:1337/announce,udp://tracker.openbittorrent.com:6969/announce" \
  --max-connection-per-server=16 --split=16 --bt-max-peers=100 \
  "magnet:?xt=urn:btih:HASH..."
```

**Important**: Start mihomo proxy first (see `network-proxy` skill). Kill it after the BT engine has resolved the metadata and connected to peers — aria2c can continue downloading without the proxy once peer connections are established.

### Recommended aria2c Flags

| Flag | Value | Reason |
|------|-------|--------|
| `--seed-time=0` | — | Stop seeding immediately |
| `--all-proxy` | `http://127.0.0.1:7890` | If behind GFW |
| `--bt-tracker` | comma-separated list | Multiple trackers for better peer discovery |
| `--bt-max-peers` | 100 | Good balance for Chinese network |
| `--max-connection-per-server` | 16 | Speed up downloads |
| `--split` | 16 | Parallel connections |

## Finding JAV Magnet Links

### Primary Source: sukebei.nyaa.si (requires proxy)

1. Start mihomo proxy
2. Query via Python requests:
   ```python
   import requests, re
   proxies = {'http': 'http://127.0.0.1:7890', 'https': 'http://127.0.0.1:7890'}
   r = requests.get(f'https://sukebei.nyaa.si/?q={CODE}&f=0&c=0_0&s=seeders&o=desc',
                     headers=headers, proxies=proxies, timeout=15)
   magnets = re.findall(r'href="(magnet:\?xt=urn:btih:[^"]+)"', r.text)
   ```

3. Sort by seeders (`s=seeders&o=desc`) for the best source.

### Alternative Sources (also require proxy)

- **javdb.com**: Returns 403 even through current proxy — unreliable
- **javbus.com**: GFW-blocked
- **javlibrary.com**: GFW-blocked

### Version Selection Heuristics

When multiple versions exist for the same JAV code, prefer:
1. **去码版 / Reducing Mosaic** (~1.5-2 GiB) — best balance of quality and size
2. **H265 1080p** (~2-3 GiB) — modern codec, smaller than H264
3. 其他版本: larger files (7-8 GiB) for original quality, only if user requests

## 琉璃神社合集（番剧/里番）

**落盘位置：** `E:\SystemCacheInfo\琉璃神社\20XX年合集\20XX年MM月合集\`（不是 Others，见下载分类规则）。

### 查“最新合集到哪个月”

用户问这句话时**必须同时给两组数**：官网已发布的最新月 + 本地实际完整的最新月，两者常差 1–2 个月。

- **权威入口：** `https://www.hacg.mov/wp/tag/%E5%8A%A8%E7%94%BB%E5%90%88%E9%9B%86`（动画合集标签页，时间倒序，第一条即最新）。
- `anime.html` 分类页和 `wp/` 首页**不可靠**：合集文章可能不在首屏或被其它文章淹没，别拿它判断月份。
- **域名会漂移且内容有滞后**：hacg.icu / hacg.mov / hacg.me / liuli.app（跳转页）。同一时刻 hacg.icu 可能还停在两个月前，hacg.mov 已更新——**两个域名月份不一致时，换域名复核，取更近的那个**。真站标题带「琉璃神社★hacg.me」。
- **访问方式：** 本机 curl / 本地浏览器直连 hacg.* 常见 `ERR_CONNECTION_RESET`；用 `web_extract`（云端抓取）可直连，或走 mihomo 代理 `127.0.0.1:7890`。`web_extract` 偶尔返回 `Keyless Exa extract failed: Unrecognized MCP response shape`，是抓取后端抖动，**原样重试一次**，不要据此判定页面不存在。
- **链接获取：** 站点不提供下载链接，正文只有简评 + 片单（`YYMMDD [Studio] 标题`）+ 一串裸 info hash，拼成 `magnet:?xt=urn:btih:<hash>` 再交给 FDM；或去站内论坛伸手区。

### 本地库存核对（空目录不算已下载）

```bash
for d in "E:/SystemCacheInfo/琉璃神社/2026年合集/"*; do
  echo "$(basename "$d")  文件数=$(ls -1 "$d" | wc -l)  $(du -sh "$d" | cut -f1)"
done
```

**月份目录存在 ≠ 已下载。** 文件数 0 / 大小 0 的目录是占位（建了没下或下失败），汇报时必须算缺失，否则会把“本地到8月”说错成“到8月”。

## 网盘 / 资源站：怎么拿到能下手的直链

Galgame、破解游戏、汉化补丁、全 CG 存档这类资源几乎只挂在网盘（百度/夸克/迅雷/PikPak/飞猫中转）。**这些网盘在无客户端、无登录的环境里没有可用的自动化路径**——别在百度分享页上耗时间，去找站点自己的直链出口（Dropbox / pCloud / 自建对象存储）。

### 优先级（决定成败的顺序）

1. **BT 种子**（有就最省事）——见 `torrent-download`
2. **站点直链出口**：Dropbox / pCloud / 自建 CDN。国内直连通常被墙，走 mihomo
3. **整合包 > 本体 + 单独补丁/存档**：用户要「游戏 + 汉化 + 存档」时，直接找把三样打在一起的包（大 1–2 GB 也值），**不要先下本体再去各站淘存档**——存档/补丁站几乎都要注册登录，是最容易卡死的一段
4. 网盘：最后手段，必须用户配合（会员/客户端/扫码）

### 技巧 1：按钮没有 href —— 从 jQuery handler 里读 AJAX 接口

下载站（WordPress + download 插件）的按钮常写成 `<a class="dlipp-dl-btn" data-rid="baidu">`，`href` 为空，点开才请求接口。curl 抓不到，`a[href]` 选择器也筛不出来。**直接读事件处理器源码**：

```js
const btn = document.querySelector('[data-rid="baidu"]');
const ev = window.jQuery._data(btn, 'events');
String(ev.click[0].handler || ev.click[0]);   // 里面就写着 action / pid 等参数
```

拿到参数后同源 fetch（自动带 cookie）：

```js
const cfg = window.wb_dlipp_config;   // {ajax_url, pid, dir, ver}
fetch(cfg.ajax_url, {
  method: 'POST',
  headers: {'Content-Type': 'application/x-www-form-urlencoded'},
  body: new URLSearchParams({action: 'wb_dlipp_front', pid: cfg.pid, rid: 'magnet'}),
  credentials: 'include'
}).then(r => r.json());   // {code:0, data:{url, pwd}}
```

实测（acgmgo.info 的 download-info-page v1.3.9）：四个按钮 `rid = baidu|ct|magnet|xunlei` 返回**同一个** Dropbox 直链——说明网盘按钮只是中转，真文件在 Dropbox。

### 技巧 2：Dropbox 直链

`dl=0` 是预览页，`dl=1` 才是文件。先 `curl -sIL` 看 `Content-Length` 核对大小，再交给 aria2c：

```bash
curl -sIL -x http://127.0.0.1:7890 "https://www.dropbox.com/scl/fi/<id>/<name>.rar?rlkey=<key>&dl=1" | grep -i content-length
aria2c -x8 -s8 --all-proxy=http://127.0.0.1:7890 --out=<name>.rar "https://www.dropbox.com/...&dl=1"
```

### 技巧 3：Cloudflare「Just a moment...」→ 换真实浏览器

curl 返回约 5 KB、`<title>Just a moment...</title>` 的页面就是 CF 挑战壳，重试无用。真实浏览器（Playwright / Edge）能过。让浏览器走代理用 Windows 系统代理（HKCU，不需要管理员）：

```bash
powershell.exe -NoProfile -Command "\$k='HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings'; Set-ItemProperty -Path \$k -Name ProxyEnable -Value 1; Set-ItemProperty -Path \$k -Name ProxyServer -Value '127.0.0.1:7890'"
```

**⚠️ 用完必须还原**（`ProxyEnable=0`）并关掉 mihomo。忘了会让用户整机所有程序持续走代理烧月度流量，而且用户不会自己发现。

### 站点备注

各站套路、积分墙、失效情况、存档路径见 `references/netdisk-direct-link.md`。

## Novel Download (Direct vs Scraping)

**User preference**: Always try direct download links first. Only scrape as last resort.

When scraping from sites like 22biqu.com is the only option:
1. First collect ALL chapter links from all pages
2. Download chapters in order with retry logic (3 attempts per chapter)
3. Verify completeness by comparing chapter count against expected total
4. 小说下载完整流程见 `chinese-novel-download` 技能（22biqu 站点细节、缩水章节警告、百度网盘流程都在那里）

## Video Download (yt-dlp / B站)

**适用**: 网站视频/电影下载。国内冷门电影（尤其刚下映的新片）B站常有完整版上传——搜「片名 完整版」是找资源的好路径。2026-08 用此法下载《牛来》成功。

**安装**: `python -m pip install yt-dlp`（装完 `yt-dlp --version` 验证）

**流程**:
1. 浏览器打开 B站搜索页 `search.bilibili.com/all?keyword=片名+完整版`，console 提取 BV 号：
   ```js
   Array.from(document.querySelectorAll('a[href*="/video/BV"]')).map(a=>a.href)
   ```
2. 批量验证哪个 BV 是完整正片（时长对得上、分辨率高）：
   ```bash
   yt-dlp --skip-download --no-warnings --print "%(title)s | %(duration_string)s | %(resolution)s" "https://www.bilibili.com/video/BV..."
   ```
   注意区分「完整版 86min」和「40min 精剪版/片段」。电影名搜索结果常混入同名无关视频。
3. 下载并合并：
   ```bash
   yt-dlp -f "bv*+ba/b" --merge-output-format mp4 -o "E:/SystemCacheInfo/Others/片名/片名.%(ext)s" "https://www.bilibili.com/video/BV..."
   ```
   未登录最高 1080P（4K / 1080P高码率需大会员，提示 `Format(s) ... are missing` 属正常）。

**⚠️ git-bash 路径坑（必读）**: yt-dlp 是 pip 装的 Windows Python 程序，git-bash 里传 `/e/SystemCacheInfo/...` 会被解析成当前盘（C:）根目录下的 `\e\SystemCacheInfo\...`——文件会下到 `C:\e\...` 错误位置，而 mkdir 建的 `/e/...` 目录是空的。**一律用 `E:/...` 或 `E:\...` 形式传 `-o` 路径**。排查信号：下载后 git-bash `ls` 找不到文件、Python `os.listdir(E:\...)` 为空，但 ffprobe（git-bash 会做 MSYS 路径转换）却能读到——说明文件在别处，用 Python 遍历 `C:\e\...` 等候选路径找回并 `shutil.move` 归位。

**坑**: 夸克网盘分享链接（pan.quark.cn/s/xxx）网页端必须扫码登录才能下载/保存，非会员还限速——遇到直接放弃，优先走 B站/其他直链。

详细流程见 `references/bilibili-video-download.md`。

## Verification

After any download:
- Check file exists at target path
- Check file size is non-zero and reasonable
- For torrents, confirm metadata was fetched (not just `.aria2` temp file)
- **路径矛盾排查**: 若 `ls`/`listdir` 找不到文件但 ffprobe 能读，是 MSYS 路径解析不一致导致文件下到了别处（如 `C:\e\...`），不是文件丢失——检查候选路径再移动
