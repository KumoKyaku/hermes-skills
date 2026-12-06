# Site Compatibility Matrix

Tested from Guangzhou, China (China Mobile). Update as sites change.

## Proxy Node Status (2026-07)

**⚠️ All proxy nodes are currently EXPIRED** — consistently returning `503 Service Temporarily Unavailable`.
The config file has `不限流量【不保证可用】` (unlimited traffic, availability not guaranteed) labels on all nodes.
Last known working: ~June 2026.

When the proxy is dead, do NOT retry — the same config = the same dead nodes.
Report to user and use direct-access alternatives.

## Direct Access (no proxy)

| Site | Status | Notes |
|------|--------|-------|
| www.22biqu.com | ✅ Works | Novel site for scraping |
| cn.bing.com | ✅ Works | Chinese Bing; filters adult content aggressively |
| www.baidu.com | ✅ Works | Strong adult content filtering; hides JAV/NSFW results |
| www.sogou.com | ✅ Works | Chinese search engine |
| httpbin.org | ✅ Works | For proxy testing |
| www.zhihu.com | ✅ Works | Q&A platform |
| github.com | ⚠️ Sometimes | API sometimes works, web often blocked |
| raw.githubusercontent.com | ⚠️ Sometimes | Unreliable |
| www.devnii.com | ✅ Works | WordPress gaming site with some JAV content |

## Requires Proxy (GFW-blocked) — Currently Unavailable

| Site | Current Status | Notes |
|------|---------------|-------|
| sukebei.nyaa.si | ⚠️ Requires proxy (proxy expired) | JAV/BT torrent search. Best source for JAV magnets. |
| google.com | ⚠️ Requires proxy | Full access through proxy |
| pixiv.net | ⚠️ Requires proxy | Pixiv art/source search |
| melonbooks.co.jp | ⚠️ Requires proxy | Japanese doujin store |
| toranoana.jp | ⚠️ Requires proxy | Japanese doujin store |
| javdb.com | ❌ 403 via proxy | Returns 403 even through proxy |
| javbus.com | ❌ Blocked | GFW-blocked |
| javlibrary.com | ❌ Blocked | GFW-blocked |
| duckduckgo.com | ❌ Blocked | GFW-blocked |
| lite.duckduckgo.com | ❌ Blocked | GFW-blocked (text-only version) |
| pixnet.net | ❌ Blocked | Taiwanese blogging platform |
| 9527bt.net | ❌ Blocked | Torrent search site |
| bttwoo.com | ❌ Blocked | BT search site |
| bafang22.com | ❌ DNS fail | Domain cannot be resolved |
| ciword.com | ❌ DNS fail | Domain cannot be resolved |

## Chinese BT/Torrent Sites (tested)

| Site | Status | Notes |
|------|--------|-------|
| www.1024bt.net | ❌ 410 Gone | Dead |
| bt.bttwoo.com | ❌ Timeout | Unreachable |

## Novel Sites

| Site | Status | Notes |
|------|--------|-------|
| www.22biqu.com | ✅ Works | Has full 神秘复苏 (1608 chapters over 9 pages). Page structure: paginated `/biqu7034/`, `/biqu7034/2/`, ... `/biqu7034/9/`. Later chapters (pages 8-9) use non-sequential hash IDs (e.g. `/biqu7034/6850626.html`). Chapter text in `<div id="content">`. |
| www.zxcs.click | ✅ Partial | 知轩藏书. Direct download links (116pan, down.zxcs.info) usually dead. Good for finding novel metadata. |
