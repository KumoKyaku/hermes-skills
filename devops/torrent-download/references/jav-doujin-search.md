# JAV & Doujinshi Search Reference

## Sukebei.nyaa.si
Primary source for JAV and doujinshi torrents. Requires mihomo proxy (direct curl from China times out, exit 28).

**URL:** `https://sukebei.nyaa.si/`

**Search parameters:**
- `q`: query (URL encoded)
- `f=0`: no filter (include all)
- `c=0_0`: all categories
- `s=seeders&o=desc`: sort by seeders descending

**Trackers to include:**
```
http://sukebei.tracker.wf:8888/announce
udp://tracker.opentrackr.org:1337/announce
udp://open.stealth.si:80/announce
udp://exodus.desync.com:6969/announce
udp://tracker.torrent.eu.org:451/announce
```

## Common JAV Search Terms
- `KAWD-722` → exact code search
- `桜由羅` → actress name

## 用户只发一个名字（女优）时：列近期作品 → 等一句「全要」

用户发来裸名字（如 `石川澪`）不是要一部，是要挑。**别直接随便下一部，也别问「你要哪部」当开场** —— 先给一张按做种降序的清单让他点名。

```bash
# 1) 搜（走代理）
curl -sL -m 30 -x http://127.0.0.1:7890 -A "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0 Safari/537.36" \
  "https://sukebei.nyaa.si/?q=<URL编码的名字>&s=seeders&o=desc"
```

- 名字搜索动辄几百条（演员名 800+ 条），**只取第 1 页按做种排序的前 6-8 条**，都是近作
- 表格四列就够：番号 / 发行日期 / 大小 / 做种，末尾一句「要哪几部，直接说番号」
- 标题里带 `[Reducing Mosaic]` 的是 1-2GiB 的精简版，跟正片分开列，让用户自己选要不要
- **列表里的项就是默认下载范围**：用户回「全要」= 表里那几条全下，不是 800 条全下。别自作多情去下整页

## 批量下载：一次 curl 拿多个 .torrent，一次 aria2c 全下

```bash
# 1) 只开代理拿 .torrent（秒级，关掉不心疼流量）
#    sukebei 下载直链 = /download/<页面ID>.torrent
cd "$LOCALAPPDATA/Temp/ishikawa"
for id in 4745754 4726074 4557990; do
  curl -sL -m 60 -x http://127.0.0.1:7890 -A "Mozilla/5.0" \
    -o "$id.torrent" "https://sukebei.nyaa.si/download/$id.torrent"
done
```

```bash
# 2) 下载前先验每个种子：番号对不对、多大
for f in *.torrent; do echo "== $f"; aria2c --show-files "$f" | grep -E "^Name:|^Total Length:"; done
# 顶层 Name 通常就是番号（MIDV-770-UC / MIDA-837），对不上就是抓错条目
```

```bash
# 3) 关代理，BT 走直连；aria2c 一条命令吃多个 .torrent
aria2c -j 3 --summary-interval=120 --seed-time=0 --file-allocation=none \
  --max-connection-per-server=16 --console-log-level=warn \
  --dir="E:/SystemCacheInfo/Others/石川澪" 4745754.torrent 4726074.torrent 4557990.torrent
```

- **aria2c 可以一次传多个 .torrent，每个种子按自己的顶层目录名（番号）自建子目录**，不用逐个指定 `--dir`。`--dir` 只写父目录（演员名）
- 这正是 aria2c 相对 FDM 的优势场景：**FDM 一次只吃一个 .torrent（见 SKILL.md Pitfall #21），aria2c 可以整批**
- `-j 3` 起手：三个并发 + 其余排队，总速能从 ~1.4MiB/s 爬到 6-7MiB/s；`-j 1` 单任务实测可跑 5.8MiB/s
- **BT 速度前 2 分钟不可信**：刚开始只有 1-2MiB/s 是 DHT/peer 摸底期，别急着调参或重启；3-5 分钟后还不破 3MiB/s 才考虑加减并发
- 批里个别种子会「做种多但几乎不动」（实测 70 seeds 卡在 38MiB）—— 单独给它补 `--bt-tracker` 或等其它下完再单独跑，别为它重启整批
- 存盘约定：`E:\SystemCacheInfo\Others\<演员名>\<番号>\`（Others 下按演员分，绝不塞进琉璃神社目录）

## 找源：列表免代理抓，拿种才走代理

- **搜列表不用开 mihomo**：`web_extract("https://sukebei.nyaa.si/?q=<名字>&s=seeders&o=desc")` 直接回表格（Exa 云端抓）；本地 `curl` 直连 sukebei 是 exit 28 超时，别拿它试
- **不要去抓 `/view/<id>` 详情页**：Exa 对单条详情页回 `CRAWL_MODERATED_SEXUAL` 拒绝提取，白花一次调用。要看文件清单就直接 `curl -x http://127.0.0.1:7890 .../download/<id>.torrent` + `aria2c --show-files`，信息更全
- 结论：**列表页 web_extract（免代理）→ .torrent 走代理 → BT 直连**，三段各走各的通道，最省流量也最快

## 死尾（tail-dead）：别为提速重启

- 页面上列的是**累计 seeders 快照，不等于当前活种子**。判活看 aria2c 进度行里的 `SD:`：`SD:0` + `DL:0B` 持续 2 分钟 = 该源当下没种子
- **下到 8x% 卡住就是典型死尾**（只差几百 MB，`SD:1-3` 却给不出数据，ETA 跳到上百小时）。调参救不了，直接换源或标「等补种」
- **⚠️ 绝对不要为了「限上传/提速」kill 重开一个正在下的种子**：重启会把 DHT/peer/种子发现全清零，原本连着的唯一完整 seed 可能再也连不上（实测：88% 的种子重启后从 `SD:4` 掉到 `SD:0-1`，再没回来）。要限速就在启动参数里带 `--max-overall-upload-limit=50K`，中途不重启
- 换源时先 `--show-files` 比对：同番号不同压制组体积/顶层名不同（如 6.9GiB `MIDV-770-UC` vs 8.1GiB `MIDV-770`），**数据不通用，只能整下**，别想着拼已完成的 88%
- **例外：进程已经死了就必须重启**。判据是日志 `stat -c %y` 停滞 + `tasklist` 里没有 aria2c（见 SKILL.md Pitfall #26）——这不叫“为提速重启”，是救回来。重启前确认 `--dir` 里的 `<种子顶层名>.aria2` 还在，进度能续
- 重启后先补一轮公开 tracker + `--bt-max-peers=120`（见 SKILL.md Pitfall #27），否则可能只连到 1-2 个 peer，白等

## 验收

- **部分选择下载（`--select-file`）时按文件逐个验**：bencode 解析 `.torrent` 的 `info.files[].length`，与实际文件大小比对，得出真实完成度和待补清单。日志进度行会撒谎（进程死后定格、重启后从 1% 重算），文件大小不会
  ```python
  # path 相对 info.name，所以 BASE 要指到 <父目录>/<种子顶层名>
  for path, length in files:
      have = os.path.getsize(os.path.join(BASE, *path.split('/')))
  ```
- `aria2c` 进程退出码 0 + 目录里 `.aria2` 控制文件全部消失 = 下完
- 每个番号目录用字节求和与 `--show-files` 的 Total Length 比对，零误差才算完整（`du -sh` 会被稀疏预分配骗，只能看趋势）
- 种子里的宣传垃圾文件（见 SKILL.md Pitfall #13）当场清掉，只留正片

## Common 学マス (Gakuen Idol Master) Doujin Circles
- 角砂糖 (よろず) — anthology/contract
- 練り物工場 (よろず) — anthology
- SUBURBAN APE (論) — 手毬 focused
- Werk (安藤周記) — 咲季 focused
- 54BURGER (まるごし) — 秦谷美鈴 focused
- 風藝WindArTeam (WindArt) — general
- 山羊羊肉専門店 (山羊羊) — 月村 focused
