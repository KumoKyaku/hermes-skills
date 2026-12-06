# MediaWiki Cloudflare Bypass via JSONP Callback

访问中国境内 MediaWiki 站点（如萌娘百科 zh.moegirl.org.cn）时，这些站点通常使用 Cloudflare 防护，直接 HTTP 请求会返回 403。

## 问题

萌娘百科、Baidu Baike 等中国 Wiki 站点的 Cloudflare 配置：
- ✅ 普通浏览器访问正常
- ❌ `curl` / `requests` / `wget` — 全部被 Cloudflare 拦截，返回 403
- ❌ `cloudscraper` Python 库 — 也被拦截
- ❌ Wayback Machine / Google Cache — 从中国网络不可达
- ❌ 高级 TLS 指纹 + 完整浏览器头 — 仍被拦截

## 解决方案：MediaWiki API + `callback` JSONP 参数

MediaWiki 的 `api.php` 接口支持 JSONP 回调（`callback=` 参数），返回纯 JSON 而非 HTML 页面。Cloudflare 的 JS Challenge 对 API 端点的 JSONP 请求通常不拦截。

### 关键 API 参数

| 参数 | 值 | 说明 |
|------|-----|------|
| `action` | `query` | 查询操作 |
| `titles` | URL-encoded 页面标题 | 如 `%E9%98%BF%E5%BA%93%E5%A8%85(%E4%B8%BA%E7%BE%8E%E5%A5%BD%E7%9A%84%E4%B8%96%E7%95%8C%E7%8C%AE%E4%B8%8A%E7%A5%9D%E7%A6%8F)` |
| `format` | `json` | JSON 输出 |
| `prop` | `extracts` | 获取页面摘要/内容 |
| `explaintext` | `1` | 纯文本输出（去掉 HTML 标签） |
| `callback` | `cb` | **关键：JSONP 回调绕过 Cloudflare** |

### 完整 API URL

```bash
# 基础查询 URL（含 callback）
url="https://zh.moegirl.org.cn/api.php"
params="action=query"
params+="&titles=%E9%98%BF%E5%BA%93%E5%A8%85(%E4%B8%BA%E7%BE%8E%E5%A5%BD%E7%9A%84%E4%B8%96%E7%95%8C%E7%8C%AE%E4%B8%8A%E7%A5%9D%E7%A6%8F)"
params+="&format=json"
params+="&prop=extracts"
params+="&explaintext=1"
params+="&callback=cb"

curl -s "$url?$params"
```

### Python 解码流程

```python
import requests, json, re, html

resp = requests.get(
    "https://zh.moegirl.org.cn/api.php",
    params={
        "action": "query",
        "titles": "阿库娅(为美好的世界献上祝福)",
        "format": "json",
        "prop": "extracts",
        "explaintext": "1",
        "callback": "cb"
    },
    headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
    timeout=15
)

# 从 JSONP 响应中提取 JSON
text = resp.text
json_str = text[text.index('(')+1:text.rindex(')')]
data = json.loads(json_str)

# 提取页面内容
page_id, page = list(data['query']['pages'].items())[0]
extract = page.get('extract', '')
# 清理 HTML 残留
extract = re.sub(r'<[^>]+>', '', extract)
extract = html.unescape(extract)
# 处理 ruby 标签
extract = re.sub(r'<ruby>.*?<rb[^>]*>([^<]+)</rb>.*?<rt[^>]*>([^<]+)</rt>.*?</ruby>', r'\1(\2)', extract)
```

### 提取内容后的清理步骤

MediaWiki API 返回的 `extract` 是简化版 HTML，需要：
1. 用 `re.sub(r'<[^>]+>', '', text)` 去掉残余标签
2. 用 `html.unescape()` 解码 HTML 实体
3. 处理 `&lt;del&gt;` / `&lt;span&gt;` / `&lt;ruby&gt;` 等特殊标签
4. 合并多余换行：`re.sub(r'\n{3,}', '\n\n', text)`

## 与其他方法的对比

| 方法 | 萌娘百科 | Baidu Baike | 通用性 |
|------|---------|------------|--------|
| 直接 curl/requests | ❌ 403 | ❌ 验证码 | ❌ |
| cloudscraper | ❌ 403 | ❌ 验证码 | ❌ |
| 浏览器头 + TLS 指纹 | ❌ | ❌ | ❌ |
| **MediaWiki API callback** | **✅** | N/A (非 MediaWiki) | ✅ MediaWiki 站点 |
| Playwright 真实浏览器 | ✅ 可行 | ✅ 可行 | ✅ 所有站点 |

## 适用站点

此方法适用于 **运行 MediaWiki 软件并被 Cloudflare 保护的站点**：
- 萌娘百科 (zh.moegirl.org.cn) ✅ 已验证
- 其他 MediaWiki 站点理论上也支持

**不适用：** 非 MediaWiki 站点（如 Baidu Baike、Fandom 等）。

## 注意事项

- `callback` 参数返回的是 JSONP，不是纯 JSON，需要手动提取
- `action=parse` 在萌娘百科被限制（`action-notallowed`），必须用 `action=query`
- `prop=revisions&rvprop=content` 也被限制
- `prop=extracts` 返回的是简化版文本，可能缺少表格、图片等信息
- Cloudflare IP 被封后，所有方法都会失败，此时只能等 IP 解封或换 IP（代理/VPN）
- 先尝试不带 `callback` 的 API 请求，如果返回 403 再添加 `callback`
