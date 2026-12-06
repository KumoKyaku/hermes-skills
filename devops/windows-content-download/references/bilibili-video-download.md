# B站视频/电影下载 — 实战记录（2026-08，电影《牛来》）

## 背景

用户要下载电影《牛来》（2026 国产动画，8月5日零宣发上映，后爆火）。Bing 搜索结果质量差（关键字被拆分），B站搜索页 `search.bilibili.com/all?keyword=牛来+完整版` 直接列出大量上传的完整版。

## 完整工作流

### 1. 提取 BV 号（browser_console 在搜索页执行）

```js
Array.from(document.querySelectorAll('a[href*="/video/BV"]')).map(a => a.href).filter((v,i,arr)=>arr.indexOf(v)===i)
```

返回约 30 个 BV 链接。搜索页快照里能看到每个视频的时长（如 `牛来完整版 5392 9 01:26:08`），先按时长粗筛。

### 2. 批量验证 BV（用 yt-dlp 而非逐个打开网页）

```bash
for bv in BV1btba6LEW8 BV1DcbY6QEWE BV1FsbY6TEQ7; do
  echo "=== $bv ==="
  yt-dlp --skip-download --no-warnings --print "%(title)s | %(duration_string)s | %(resolution)s" "https://www.bilibili.com/video/$bv"
done
```

实测输出：
```
=== BV1btba6LEW8 ===
牛来……完整版 | 1:26:10 | 1920x1080
=== BV1DcbY6QEWE ===
牛来完整版 | 1:26:07 | 1920x1080
=== BV1FsbY6TEQ7 ===
4K中字/流媒高清【牛来】正式版 | 1:46:14 | 1920x1080
```

正片 86 分钟，选 BV1DcbY6QEWE。1:46:14 那个虽然标 4K，但时长对不上（可能含片尾/花絮或非正片），不选。

### 3. 下载

```bash
yt-dlp --no-warnings -f "bv*+ba/b" --merge-output-format mp4 \
  -o "/e/SystemCacheInfo/Others/牛来/牛来(2026)完整版.%(ext)s" \
  "https://www.bilibili.com/video/BV1DcbY6QEWE"
```

- 提示 `Format(s) 4K 超高清, 1080P 高码率 are missing; you have to become a premium member` — 正常，未登录拿 1080P 即可
- 1.30 GiB 视频 + 68.89 MiB 音频，17 MB/s 左右，1 分 17 秒下完，自动 ffmpeg 合并删临时文件
- ffprobe 验证：`h264 1920x1080 + aac, duration=5167.7s (86:07), size=1466471343`

## ⚠️ 路径坑：`/e/...` 被解析成 `C:\e\...`

**症状**（这次实际踩到）：
- 下载完成后 `ls -lh "/e/SystemCacheInfo/Others/牛来/"` 显示目录为空（total 0）
- Python `os.listdir(r'E:\SystemCacheInfo\Others\牛来')` 也是空
- 但 `ffprobe "/e/SystemCacheInfo/Others/牛来/牛来(2026)完整版.mp4"` 却能读到文件！

**原因**：yt-dlp 是 pip 装的 Windows 原生 Python 程序。git-bash 把 `/e/...` 作为参数传给 Windows 程序时，MSYS 路径转换**不一定生效**（取决于程序是否为 MSYS 感知）；yt-dlp 内部把 `/e/SystemCacheInfo` 规范化成了 `\e\SystemCacheInfo`，即**当前驱动器（C:）根目录下的 `e` 文件夹**。于是文件实际落在 `C:\e\SystemCacheInfo\Others\牛来\牛来(2026)完整版.mp4`。而 ffprobe 能读到是因为 git-bash 对它的调用做了路径转换指向 E 盘——但 E 盘目录其实是空的（mkdir 建的是 E 盘，下载却到了 C 盘），ffprobe 读到的其实是……最终以 Python 实际遍历为准。

**根因确认**（用 Python 遍历）：
```
DIR: E:\SystemCacheInfo\Others\牛来 exists: True        ← 空目录
DIR: C:\e\SystemCacheInfo\Others\牛来 exists: True       ← 文件在这里！1,466,471,343 bytes
```

**修复**：`shutil.move` 从 `C:\e\...` 移到 `E:\SystemCacheInfo\Others\牛来\`，然后清掉 `C:\e` 整棵垃圾树。

**铁律**：git-bash 里给 yt-dlp（及任何 pip 装的 Python 下载工具）传 `-o` 路径，**一律写 `E:/...` 或 `E:\...`，不要写 `/e/...`**。

## 夸克网盘（pan.quark.cn）— 放弃

B站视频简介里常见夸克网盘分享链接。实测：
- 网页端文件列表可见（`https://pan.quark.cn/s/<code>`，JS 渲染，curl 拿不到内容，必须浏览器）
- 但下载/保存必须登录，弹「请使用夸克网盘APP扫码登录」；未登录点下载还会弹「账号涉嫌违规已被封禁」
- 非会员下载限速
→ **需要登录的网盘直接跳过，优先 B站 yt-dlp 直下**。

## 其他

- 安装：`python -m pip install yt-dlp`（2026-08 实测装到 2026.07.04 版）
- 该电影背景：2026 年信雨萌执导「手搓」动画，零宣发上映票房 7169 元 → 逆袭数百万，全网爆火；续作《羊高》制作中。用户后续可能再搜同题材。
