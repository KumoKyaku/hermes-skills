# 22biqu.com URL Patterns (Site Investigation: 2025-07-01)

## Novel: 神秘复苏 (Ghostly Revival) — 1608 chapters

### Page Structure

| Page | URL | Chapter Range | URL Format |
|------|-----|---------------|------------|
| 1 | `/biqu7034/` | 1-212 | Sequential IDs |
| 2 | `/biqu7034/2/` | 201-400 | Sequential IDs |
| 3 | `/biqu7034/3/` | 401-600 | Sequential IDs |
| 4 | `/biqu7034/4/` | 601-800 | Sequential IDs |
| 5 | `/biqu7034/5/` | 801-1000 | Sequential IDs |
| 6 | `/biqu7034/6/` | 1001-1200 | Sequential IDs |
| 7 | `/biqu7034/7/` | 1201-1408 | Sequential IDs |
| 8 | `/biqu7034/8/` | 1399-1608 | **Hash IDs** |
| 9 | `/biqu7034/9/` | 1597-1608 | **Hash IDs** (sparse) |

### CRITICAL: URL Format Change on Pages 8-9

**Pages 1-7** use predictable sequential IDs:
- `/biqu7034/1.html` → 第1章
- `/biqu7034/100.html` → 第100章

**Pages 8-9** use random hash IDs:
- `/biqu7034/6850588.html` → 第1599章
- `/biqu7034/6850594.html` → 第1600章
- `/biqu7034/6850626.html` → 第1605章
- `/biqu7034/10935372.html` → 第1606章
- `/biqu7034/26957715.html` → 第1607章
- `/biqu7034/26957720.html` → 第1608章

**Side stories (番外):**
- `/biqu7034/37494030.html` → 番外：第四章招魂（3）
- `/biqu7034/37494031.html` → 番外：第五章王平
- `/biqu7034/37494032.html` → 番外：第六章旧路
- `/biqu7034/37494033.html` → 番外：第七章坠狱
- `/biqu7034/37494034.html` → 番外：第八章酒店故人（新年快乐）

### Regex to Extract Chapter URLs

The pattern `r'href="(/biqu7034/\d+\.html)"'` will **miss** all chapters on pages 8-9.

**Correct regex** (matches chapter number in link text, not URL):
```python
re.findall(r'href="([^"]+)"[^>]*>.*?第(\d+)章', r.text)
```

### Link Text Format (Page 8+)

Links on pages 8-9 have a sort-number prefix:
```
1612.第1608章 番外：（招魂2）
1611.第1607章 番外：招魂（1）
1610.第1606章 番外：纸人
1609.第1605章 葬礼
```

The regex still matches because it looks for `第(\d+)章` anywhere in the link text.

### Content Extraction Patterns

```python
# Priority order:
1. r'<div id="content"[^>]*>(.*?)</div>'   — most reliable
2. r'<div class="content"[^>]*>(.*?)</div>'  — fallback
3. r'<article[^>]*>(.*?)</article>'          — rare
4. Extract <body>, strip all tags             — last resort
```

### Verified Facts

- Total chapters in `神秘复苏`: **1608** (not 1713 or 1734)
- Chapter 1599 URL: `/biqu7034/6850588.html` (2823 chars of content)
- Chapter 1600 URL: `/biqu7034/6850594.html` (1671 chars of content)
- Minimum content threshold: 50 chars (shorter = likely parsing error)
- Rate limiting needed: 0.5s between requests
- Encoding: always `r.encoding = 'utf-8'`
- Retry: 3 attempts with 1s backoff
