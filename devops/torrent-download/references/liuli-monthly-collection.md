# 琉璃神社月度合集下载流程

用户每月例行任务：下载琉璃神社最新月度合集（里番合集包，约 11-13 GiB/月）。

## 本地目录约定

```
E:/SystemCacheInfo/琉璃神社/20XX年合集/20XX年MM月合集/
```
- 2026 年已存：01-09 月（08/09 月 aria2c 直连下完；08月 8.2G/40文件，09月 8.4G/47文件）
- 合集发布滞后：N 月合集约在 N+1 月 15-16 号发布（如 6 月合集 7/16 发布，7 月合集 8/16 左右）

## 域名现状（2026-09-05 验证）

- **www.hacg.mov** ✅ 可用（主站，WordPress，路径 /wp/；合集文章页 URL 形如 `/wp/102860.html` 纯数字 ID，不再是 slug 模式）
- **www.hacg.me** ✅ 可用（同源镜像）
- hacg.ist ✅ 仍可参考（2026-08-09 验证为主站；神社域名常轮换，失效就用 hacg.mov/me）
- hacg.casa / hacg.la ⚠️ 曾是镜像（liulishe.ooo 公告 2026-04 提到 hacg.casa/wp）；liulishe.ooo 是地址公告页，域名轮换时去那找最新地址
- hacg.icu ⚠️ 能打开但**列表内容过期，不能用来判断"最新到几月"**：`www.liuli.app`（地址公告页）把它指为真站，但它的 `wp/anime.html` 停在旧月份，已经发布的新合集不显示——只认 hacg.mov 的 tag 页
- 直连被 RST（curl `exit 35` / 浏览器 `ERR_CONNECTION_RESET`）时，`web_extract` 抓同一 URL 通常能正常取回页面（云端出口）——先试它，比开 mihomo 省流量
- www.liuli.in ❌ 已彻底失效：有 FingerprintJS 指纹跳转保护（curl 只能拿到跳转页），跟随 `tr_uuid&fp=` 跳转后落到 **ww38.liuli.in 停放页（HTTP 502）** → 域名已被注册商接管。别在 liuli.in 上浪费时间

## 快速检查"最新合集出了没"（用户每月例行）

1. **先查本地，但要验证非空**：`ls "E:/SystemCacheInfo/琉璃神社/20XX年合集/"` 只给目录名，**空目录会被当成"已下"**——实测 `2026年08月合集` 目录存在但 0 文件 0 字节（建目录后下载中断的残留）。逐月用 `find <目录> -type f | wc -l` / `du -sh` 验证，非空才算有
2. **再查官网合集标签页**（比站内搜索更快，所有月度合集一页列全、按时间倒序）：
   ```
   https://www.hacg.mov/wp/tag/%e5%8a%a8%e7%94%bb%e5%90%88%e9%9b%86
   ```
   tag slug 是 `动画合集`（URL 编码 `%e5%8a%a8%e7%94%bb%e5%90%88%e9%9b%86`）。curl 抓这个页面，
   `grep -oE 'href="[^"]*"[^>]*>[^<]*合集'` 即可列出全部月合集标题+文章链接，无需浏览器。
   ⚠️ 直连 SSL 可能被掐（curl exit 35 / HTTP 000）——开 mihomo 代理后 curl 稳定 200。
3. **对照发布规律**：N 月合集约 N+1 月 15-16 号发布

   | 合集 | 发布日期 |
   |------|---------|
   | 2026年09月合集 | 2026-10-16 18:41（文章 103154） |
   | 2026年08月合集 | 2026-09-16（文章 103024） |
   | 2026年07月合集 | 2026-08 中下旬（09-05 已在站上，文章 102860） |
   | 2026年06月合集 | 2026-07-16 |
   | 2026年05月合集 | 2026-06-16 |
   | 2026年04月合集 | 2026-05-16 |
   | 2026年03月合集 | 2026-04-15 |
   | 2026年2月合集 | 2026-03-15 |
   | 2026年1月合集 | 2026-02-15 |

   发布前一周查不到是正常的，别下结论说"没出"——直接告诉用户预计日期即可。

## 查找流程

1. 站内搜索（curl 走代理）：
   ```
   https://www.hacg.mov/wp/?s=<URL编码关键词>
   ```
2. 打开合集文章页，URL 模式：`https://www.hacg.mov/wp/<文章ID>.html`（合集标签页的链接里有 ID）

3. **提取磁力 hash**：文章正文里唯一的 40 位 hex 就是整月合集包的 btih（无 `magnet:?xt=urn:btih:` 前缀，是裸 hash，页面里 `magnet:?xt=urn:btih:` 只出现在页脚模板文字里，别 grep 那个）。
   ```bash
   curl -s -m 15 -L "<文章URL>" -A "Mozilla/5.0 (Windows NT 10.0; Win64; x64)" | \
     grep -oE "[0-9a-f]{40}" | sort -u
   ```
   验证方法：对比本地已有月份的页面 hash 与已知磁力（如 2026年03月页面 hash = `7cb8cbcf9b5c11bdffe70b960869406ae59d1163`，与历史记录一致），确认"页面唯一 hash = 整月包"。
   注意：页面可能包含单部作品的 hash 段落，但整月包 hash 通常就是页面唯一的 40-hex 串。

## 下载前：aria2c 探活 + 内容验证（新增推荐步骤，2026-09-05 实测）

FDM 解析磁力可能卡"请求信息中"很久（07月合集实测卡 10+ 分钟），别干等。下 13GiB 大包前先用
aria2c 探活并验证内容（~90s 内出结果，只下元数据不占流量）：

```bash
cd "$LOCALAPPDATA/Temp"
aria2c --bt-metadata-only=true --bt-save-metadata=true --bt-stop-timeout=80 --seed-time=0 \
  --bt-tracker="http://sukebei.tracker.wf:8888/announce,http://tracker.tasvideos.org:6969/announce,http://tracker.bt4g.com:2095/announce,http://tracker2.itzmx.com:6961/announce,udp://tracker.opentrackr.org:1337/announce,udp://tracker.openbittorrent.com:6969/announce" \
  "magnet:?xt=urn:btih:<40位hex>"
```

- 成功标志：`[MEMORY][METADATA] ... Download complete` + 存出 `<hash>.torrent`（CN≥1 即可，单 tracker 502 不影响——07月合集实测 sukebei.tracker.wf 报 502 但其余 tracker 兜底成功）
- 然后 `aria2c --show-files <hash>.torrent` 秒级列出种子内容：顶层目录名/文件清单/总大小
  - 07月合集实测：Name=`2026年07月合集`，Total Length=13GiB（14,493,322,778），含 `07月海报/ 08月预告/` 等，与 06 月结构一致 → 确认 hash 对应正确内容
- aria2c 也 `CN:0` 持续 90s+ = 死种，直接告诉用户换源/忽略
- **探活成功后：别等 FDM 慢慢解析磁力，直接喂 .torrent**（全流程 2026-09-05 07月合集验证成功，见 SKILL.md Pitfall #17）：
  1. 若 FDM 里已有同 hash 磁力任务卡"请求信息中"→ GUI 选中该行（Down 键）→ Delete 删掉 → Esc/Enter 关确认框 → 查 Softdeluxe 库确认 id 消失
  2. `terminal(background=true, ... ./fdm.exe 'C:/Users/Sun47/AppData/Local/Temp/<hash>.torrent')` — **任务创建即带齐 destinationPath+title，零"请求信息中"等待，直接开下**
- 下载完成后**字节求和验证**：python os.walk 求目录字节总和 == `aria2c --show-files` 的 Total Length（07月实测 14,493,322,778 零误差）
- **完成后更新本地记录**：`E:/SystemCacheInfo/琉璃神社/全部合集磁力链.txt` 追加该月 hash 行、更新"本地磁盘状态"段落（2026年: 01-07月 全齐）——用户靠这个文件追踪已下月份

## 只看简体：只下 CHS/GB（用户明确要求，长期有效）

用户只看简体中文，**繁体 CHT/BIG5 和无字幕的 RAW/720P/720P Hi10P 都不要，以后也不下**。全库已按此清过一轮（释放 356 GiB）。

下之前用 `--select-file` 只挑 CHS + 周边小文件，包体积从 8.3GiB 降到约 2.8GiB：

```bash
aria2c --show-files <hash>.torrent   # 看 idx 与路径
# 保留 /CHS/、*海报/、*预告/、*.txt、Subs.zip、Fonts.zip；跳过 /CHT/ /BIG5/ /RAW/ /720P*/
aria2c --select-file=<idx列表> --dir="E:/SystemCacheInfo/琉璃神社/2026年合集" "<magnet>"
```

- 老合集（2019-2020 樱都字幕组）简体目录叫 `GB/`、繁体是 `BIG5/`，**按目录名判语言，别只认 `.chs` 后缀**（只按后缀删会漏掉整批 BIG5）
- 极少数作品整包内只有 RAW ——下完对比该月作品清单，缺简体再单独补
- 已下完整包要瘦身：用 `liuli-series-organizer` 的 `scripts/purge_noncn.py --delete`（两棵树全扫、按 inode 算真实释放、保留只有非简体版的孤儿）

### 2026年9月起包内命名变了

视频不再是 `[260828][Studio]Title.chs.mp4`，而是连写 `260925魔人NTR騎士_第1話_副标题_chs.mp4`（无方括号、下划线分隔、`_chs/_cht` 后缀）。整理脚本 `execute_series_v4.py` 已加策略 J；不更新会整月 27 个文件全部解析失败、既不归类也不进单集清单。

### 完成校验（比 du 靠谱）

文件数对得上、`0 字节文件 == 0`、残留 `.aria2 == 0`、CHS/CHT/RAW 分项计数与 `--show-files` 清单一致。

## 下载：先给 aria2c 60 秒探速，再决定用谁

aria2c 直连的结果**按会话波动，不能预先断定失败**：同一台机器、同样三个公共 tracker（`udp://tracker.opentrackr.org:1337`、`udp://open.tracker.cl:1337`、`udp://tracker.openbittorrent.com:6969`），有的月份 `DL:0B`，有的月份直接跑满 11-21 MiB/s（实测 08/09 月合集共 16.4GiB，`-j 2` 两路并行，20 分钟内下完）。

决策流程：
1. 直接起 aria2c（background + `notify=true`），加上述 3 个公共 tracker，`--file-allocation=none --seed-time=0`，需要多个月份就一次传多个磁力 + `-j 2`
2. `process(action='poll')` 看进度行：出现 `DL:>1MiB` 就让它跑完——比 FDM 省掉 GUI 确认/路径纠偏全部麻烦
3. 只有 `CN:>0` 但 `DL:0B` 持续 2 分钟，才切下面的 FDM 流程

**症状（切 FDM 的信号）**：aria2c 能拿到元数据（`[MEMORY][METADATA]` 下载完成，总大小 11-13GiB 可见），连接大量 peer（CN:50-80），但 `DL:0B` 持续 —— GFW 掐 BT 数据流（同 IPZZ-276 案例）。

**有效方案：Free Download Manager（FDM）**

```bash
# FDM 是 GUI 程序：必须 background 启动（前台会卡到超时）
terminal(background=true, command="cd '/d/Program Files/Softdeluxe/Free Download Manager' && ./fdm.exe '<magnet>'" )
```

- **弹窗行为不固定，传完后截图确认**（2026-08-09 / 2026-09-05 实测）：
  - FDM **已在运行** + 记住了上次保存路径 → **不弹窗**，任务直接进队列自动开始下载，路径沿用上次（实测月合集落 `E:\SystemCacheInfo\琉璃神社\2026年合集\`，种子顶层自建 `2026年MM月合集\`）
  - FDM 未运行 + 有路径记忆 → 可能弹"添加下载"对话框，任务仍会用记住的路径自动开始
  - FDM 未运行 + 无路径记忆 → 弹窗等用户确认路径
- ⚠️ **磁力任务可能长期卡"请求信息中"（10+ 分钟）≠ 死种**——见 SKILL.md Pitfall #17 反向情形：用 aria2c 探活判定死活，别用 FDM 状态判定
- 月合集场景：保存路径应为 `E:\SystemCacheInfo\琉璃神社\2026年合集\`（FDM 记住的正是这个父目录，种子顶层 `2026年MM月合集` 自动建子目录，无需手动指定 MM月目录）
- 可截图确认 FDM 窗口状态（PowerShell CopyFromScreen 流程，见 windows-desktop-control 技能）

## ⚠️ aria2c 进度判断：只认进度行

- `(Get-Process aria2c).WriteTransferCount` 在满速下载时增量读出来是 **0 MB**（aria2c 走自己的缓冲写路径，进程 IO 计数不反映）——别据此判"卡死"
- `du -sh` 在 BT 稀疏预分配下启动就显示 2.0G，不是进度
- 唯一可信源是 `process(action='poll')` 的进度行：`[DL:11MiB][#a3a0da 4.6GiB/8.1GiB(58%)]`；完成判据是后台进程退出 + 字节求和 == `--show-files` 的 Total Length

## ⚠️ 先写记录文件，再起下载

`全部合集磁力链.txt` 的更新安排在**起下载之前**：BT 满速写入时目标盘 IO 饱和，`patch` 工具在 E: 上会卡到超时（实测 420s 无响应）。要么提前写，要么改成 `write_file` 落一个带重试的 python 脚本执行。

## ⚠️ 嵌套目录坑（2026-08 实战踩坑）

琉璃神社月合集种子的**顶层文件夹名与目标目录同名**（如 `2026年06月合集`）。

- **aria2c 下载时**：在目标目录内又建一个同名目录（`2026年06月合集/2026年06月合集/`），
  里面全是 **0 字节占位文件 + 空目录**（种子目录结构占位），下载失败后残留 → 24K 垃圾壳。
- **FDM 下载时**：检测到种子顶层文件夹与目标目录同名 → **直接平铺写入目标目录**，无嵌套。

**处理**：
1. 下载完成后必须验证目录结构（对照 04/05 月合集：`MM月海报/ 下月预告/ 简评.txt CHS/ CHT/ Fonts.zip RAW/ Subs.zip` 平铺）
2. 发现 `X月合集/X月合集/` 嵌套空壳：先确认 `find -type f -size +0` 无非空文件，再 `rm -rf` 嵌套层
3. 同时清理 `.aria2` 控制文件残留（`rm -f *.aria2`）

## FDM 数据库（Softdeluxe 版 v6.34，2026-09-05 确认）

**⚠️ 本机有两个 FDM 数据库，别用错！**

```
✅ 在用：C:/Users/Sun47/AppData/Local/Softdeluxe/Free Download Manager/db.sqlite
   （表 downloads，列：id/uuid/url/destinationPath/title/creationTime/finishedTime/flags）
❌ 废弃：C:/Users/Sun47/AppData/Local/Free Download Manager/fdm.sqlite
   （旧 ORG 版残留，2024-05 后不写，路径指向已删除的 D:/下载）
```

- **新任务在"请求信息中"阶段就落库**（id 递增可见），但 destinationPath/title 为 NULL，解析出元数据后填充——所以查库能确认"任务已进队列"，但内容/路径要等解析
- 已完成月合集任务：`destinationPath = E:/SystemCacheInfo/琉璃神社/2026年合集`（父目录），`title = 2026年MM月合集`，flags≈546314847
- 监控进度仍以文件系统为主：`ls` 目标目录看 `*.fdmdownload` 后缀临时文件（大小增长即下载中；完成后后缀消失 + `du -sh` ≈ 逻辑大小才算完，见 SKILL.md Pitfall #15）

## 备用思路（未验证，仅记录）

- 琉璃神社官方"不提供下载链接"（文章底部有免责声明），磁力 hash 是作者直接贴正文里的
- 评论区可能有补链，但官方警告"不要点击评论区不明链接"（防诈骗）
