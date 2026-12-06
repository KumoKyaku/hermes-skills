# 爱下电子书 (ixdzs8.com) TXT 直链下载流程

最省事的直链 TXT 来源: 无需百度网盘扫码、无需一章一章爬站。2026-08 实测《百世飞升》(963章, 397万字) 全流程验证通过。

## 发现书籍

1. 直接搜 `ixdzs8 <书名>`(Bing/百度均可),或站内搜索 `https://ixdzs8.com/bsearch?q=<URL编码书名>`
2. 书目页 URL 形如 `https://ixdzs8.com/read/<bookid>/`,`<bookid>` 是纯数字
3. 页面 meta 里有 字数/章节数/状态/最新章节 等关键信息,先看这些判断是否值得下载

## 找下载链接

书目页 HTML 的 `.n-btn` 区块:
```html
<span class="btn-solid"><a href="https://down7.ixdzs8.com/387736.zip">TXT下载</a></span>
```
即下载直链为 `https://down7.ixdzs8.com/<bookid>.zip`。

## 下载(大文件用断点续传)

```bash
curl -sI "https://down7.ixdzs8.com/<bookid>.zip" -H "User-Agent: Mozilla/5.0"   # 看 Content-Length + Accept-Ranges
curl -sL -C - -o bssf.zip "https://down7.ixdzs8.com/<bookid>.zip" -H "User-Agent: Mozilla/5.0" --max-time 300
# -C - 断点续传: 前一次超时留下的部分文件会自动续传,不会重新下载
```

## 解压 + 编码坑

- ZIP 内是单个 `<书名>.txt`,实测为 **GB18030 编码**(不是 UTF-8!直接 utf-8 读会 UnicodeDecodeError)
- 解压后先二进制读、依次试 `gb18030` → `utf-8` → `gbk` decode
- 交付用户前转成 UTF-8 存到用户主目录(如 `C:\Users\Sun47\<书名>.txt`)

## 章节验证(中文数字标题坑)

很多书前期章节标题是中文数字(`第一章第三世`),后期才用阿拉伯数字(`第955章`)。
正则 `第(\d+)章` 只匹配阿拉伯数字,会误报大量"缺失章"。用:

```python
cn = {'零':0,'一':1,'二':2,'两':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9}
def cn2int(s):
    if not s: return None
    if s.isdigit(): return int(s)
    if '十' in s:
        a, b = s.split('十')
        return (cn.get(a,0) or 1)*10 + (cn2int(b) if b else 0)
    if '百' in s:
        a, b = s.split('百')
        return (cn.get(a,0) or 1)*100 + (cn2int(b) if b else 0)
    return cn.get(s)
```

- 缺个别章号(如 617/860/932)往往是原站作者跳号,不是文件缺内容 — 检查该章号前后标题确认(前后章号连续且内容衔接自然 = 跳号)
- 状态显示"连载中"也可能是已完结: 看最新章节是否为"完本感言/完本公告"
- 该站 TXT 章节标题有时挤在同一行(标题未换行),逐行匹配会漏;按 `第(.+?)章` 全文本扫描更稳
