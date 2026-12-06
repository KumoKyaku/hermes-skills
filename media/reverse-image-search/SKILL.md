---
name: reverse-image-search
description: Use when user asks image source. Baidu/Sogou/trace.moe.
---

# 以图搜图 / 图片来源识别 (Reverse Image Search)

## 触发条件
- 用户发图问"出自哪里 / 这是什么角色 / 这图哪来的"
- 需要识别动漫插画、游戏CG、角色图来源

## 流程（按顺序，可用就停）

### 0. 先用 vision_analyze 提取特征（免费、零网络）
- 记录：发色、瞳色、发型、发夹/配饰、服装（衬衫/领带/裙子/袜子）、手持物品（手机颜色/摄像头）、背景
- 判断画风：动画截图 vs 游戏CG vs 插画 vs AI生成 → 决定后续走哪条路

### 1. 百度识图网页版（无需代理，首选）
- Playwright(channel=msedge, headless) 打开 `https://graph.baidu.com/pcpage/index?tpl_from=pc`
- 页面直接有 `input[type="file"]`，set_input_files 上传即可
- 结果页文本含"图中可能是动漫女孩" + **相关商品** + **相似图片**
- **相关商品是重要线索**：连续出现同一作品/轻小说标题时，大概率就是来源（实测：《救了遇到痴汉的S级美少女才发现是邻座的青梅竹马》连续3次出现）
- 相似图片 URL 形如 `mms*.baidu.com/it/u=...`，下载后 vision_analyze 逐张对比确认是否同一角色
- 点相似图跳 graph.baidu.com/s? 轮播页，无直接来源链接
- 脚本: `scripts/baidu_shitu_search.py`

### 2. 搜狗识图（无需代理）
- Playwright 打开 `https://pic.sogou.com/`，`input[type="file"]` 上传
- 自动跳转 ris.sogou.com 结果页，相似图在 `*.piccdn.sogoucdn.com`
- 同样下载逐张对比

### 3. trace.moe（判断是否动画截图，无需代理）
- `curl -X POST "https://api.trace.moe/search?anilistInfo=true" -F "image=@<img>"`
- 看 JSON 里 similarity 和 anilist 信息
- **similarity 全部 <60% = 不是动画截图**（是插画/游戏CG），别再按动画找

### 4. 需要代理的路子（先查 mihomo 是否活着）
- 检查：`curl -x http://127.0.0.1:7890 https://www.google.com -o /dev/null -w "%{http_code}"` → 302=活，000=死
- SauceNAO：API 匿名 403（需 API key）；网页版上传可用（Playwright context proxy），低相似度结果默认隐藏需展开
- ascii2d：Cloudflare 挑战，curl 必 403，浏览器也不稳
- Google Lens (lens.google.com/upload)：代理IP触发风控 sorry 页，基本不可用

## 坑 (Pitfalls)
- 百度识图 API：`curl -F image=@... graph.baidu.com/upload` 返回 `{"status":1,"msg":"Reject"}` — 别走 API，用网页版
- cn.bing.com 图片搜索无文件上传入口；强制国际版(en-US)会 302 跳回国内版 — 直接跳过 Bing
- Bing 网页搜索在直连网络下返回劫持垃圾结果（鲁大师等）— 别用 urllib 刮 Bing
- Playwright：`channel="msedge"` + `executable_path="C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"`；代理在 `new_context(proxy=...)` 传，不是 launch
- 代理按用户习惯"用后即关"，用完记得关 mihomo
- 相似图列表第一张往往是原图本身（搜索引擎把上传图也收录为相似图），对比时跳过

## 验证
- 最终结论要有依据：要么识图引擎给出来源页，要么相关商品/角色特征与已知作品吻合
- 仅凭特征相似不能 100% 定论，不确定时如实说明并给下一步选项（如开代理深挖 ascii2d/yandex）
