# Unity 编辑器下载失败排查（中国大陆）— 2026-08-16 实测

## 症状
Unity Hub 下载最新版 Unity 时失败，报 **"Editor application Download failed: Validation Failed"**，本机无任何已安装编辑器。

## 根因链
1. Unity 编辑器安装包托管在 Akamai CDN：`download.unity3d.com`
2. Akamai 按请求出口 IP 做 GEO 路由：中国大陆 IP（含**香港代理节点**出口）→ 302 重定向到 `download.unitychina.cn`（阿里云上海 OSS）
3. 新版 Unity（如 6000.5.8f1，2026-08-12 发布）**尚未同步到中国镜像** → 阿里云返回 `NoSuchKey` XML 错误
4. Unity Hub 拿到 XML 而非安装包 → 校验失败 "Validation Failed"

## Unity releases API（获取真实下载 URL）
```
https://services.api.unity.com/unity/editor/release/v1/releases?version=6000.5.8f1
```
返回 JSON：`results[0].downloads[]` 含各平台安装包 URL、大小、模块列表。Windows x64 直链格式：
```
https://download.unity3d.com/download_unity/<hash>/Windows64EditorInstaller/UnitySetup64-<version>.exe
```
本机可直连此 API（不墙）。

## 诊断命令
```bash
# 看 302 重定向目标（确认 GEO 路由）
curl -sI -D - -o /dev/null "https://download.unity3d.com/download_unity/<hash>/Windows64EditorInstaller/UnitySetup64-6000.5.8f1.exe"
# → Location: https://download.unitychina.cn/... （被重定向）

# 走代理后的真实响应（跟随重定向，看是否拿到文件）
curl -sL -x http://127.0.0.1:7890 -r 0-1048575 -o /tmp/test.bin "https://download.unity3d.com/..."
head -c 200 /tmp/test.bin
# 正常: MZ 开头 (exe)  |  失败: <?xml ...><Error><Code>NoSuchKey</Code>
```

## 修复：Clash 规则注入强制台湾节点
```bash
# 1. 备份配置
cp "$HOME/OneDrive/翻墙/Clash_1777610321.yaml" "$HOME/OneDrive/翻墙/Clash_1777610321.yaml.bak.$(date +%H%M%S)"

# 2. 在 rules: 锚点后插入（python 脚本替换，保证排在最前）
#    - DOMAIN-SUFFIX,unity3d.com,🇹🇼 台湾4h

# 3. 重启 mihomo（kill 旧进程 + background 重新启动，路径用 Windows 原生格式 C:\...）

# 4. 验证走对节点：process log 应显示
#    [TCP] ... --> download.unity3d.com:443 match Match using 🐟境外网站[🇹🇼 台湾4h]

# 5. 测速（本机实测 ~4.5 MB/s，3.8GB 约 15 分钟）
curl -sL -x http://127.0.0.1:7890 --max-time 30 -o /tmp/spd.bin "https://download.unity3d.com/..."
stat -c%s /tmp/spd.bin
```

## 节点选择经验
- **香港节点（🇭🇰 香港2h）也被 Akamai 判为中国区** → 仍 302 到中国镜像 → NoSuchKey
- **台湾节点（🇹🇼 台湾4h）实测可绕过**，拿到真实 206 文件
- 试节点技巧：`curl -r 0-5242880` range 请求，看返回 206（真文件）还是 302/404（被重定向）
- 后台保持 mihomo 运行，Unity Hub 重新点 Install 即可（若 Hub 不走系统代理，需手动 curl 下载安装包）

## 注意事项
- 修改 Clash 配置前**必须备份**（用户订阅配置，改坏影响翻墙）
- 规则插入要在 `rules:` 锚点之后第一行，保证优先于 GEOIP/MATCH
- 下载完成后可把配置恢复或保留（保留无害，仅 unity3d.com 走台湾）

## ⚠️ 关键教训：改 Clash 规则 + 系统代理后 Hub 依然失败（2026-08-16 实测）

只做 Clash 规则注入 + 设系统代理（`reg add HKCU\...\Internet Settings /v ProxyServer /d 127.0.0.1:7890` + 重启 Hub）**不够**。原因：

1. **Unity Hub 对中国用户强制使用中国镜像**，根本不请求国际 CDN：
   - Hub 缓存在 `%APPDATA%\UnityHub\releases.json`（注意是 **Roaming** 不是 Local！），所有版本的 `downloadUrl` 字段都指向 `download.unitychina.cn/...`
   - 也就是说 Hub 的下载源被写死成中国镜像，走不走代理都撞 NoSuchKey → 此时错误从 "Validation Failed" 变成 **"Download failed: Response status was 404"**
   - mihomo 日志可确认：`public-cdn.cloud.unitychina.cn → 🧱国内网址[DIRECT]`，Hub 直连中国 CDN
2. **唯一可靠方案：绕过 Hub，手动下载完整安装包 + 手动安装**

## 最终可靠流程（绕过 Hub 下载）

```bash
# 1. 从 releases API 拿 Windows x64 安装包 URL 和 MD5
#    integrity 字段是 "md5-<base64>"，需 base64 解码成 hex
curl -s "https://services.api.unity.com/unity/editor/release/v1/releases?version=<版本>" -o /tmp/u.json
python -c "
import json, base64
d = json.load(open('/tmp/u.json', encoding='utf-8'))
r = d['results'][0]
for dl in r['downloads']:
    if dl['platform'] == 'WINDOWS' and 'X86_64' in str(dl.get('architecture','')):
        print('url:', dl['url'])
        print('size:', dl['downloadSize']['value'])
        raw = base64.b64decode(dl['integrity'][4:])  # 去掉 'md5-' 前缀
        print('MD5 hex:', raw.hex())
        break
"

# 2. 后台 curl 走代理下载（--retry 3 防断；约 4-11 MB/s，3.8GB 约 7-15 分钟）
terminal(background=true, notify_on_complete=true,
  command='cd /e/SystemCacheInfo/Others && curl -sL -x http://127.0.0.1:7890 --retry 3 --retry-delay 5 -o UnitySetup64-<版本>.exe "<国际CDN直链>"')

# 3. MD5 校验（必须匹配 API 的 hex，官方 size 与文件大小也必须一致）
python -c "import hashlib; ..."  # md5 整个文件

# 4. 启动安装器（自带 UAC 提权，用户屏幕会弹安装向导）
start "" "E:\SystemCacheInfo\Others\UnitySetup64-<版本>.exe"
#    安装目录保持默认 C:\Program Files\Unity\Hub\Editor\<版本>\  → Hub 自动识别
#    普通用户无法直接写 Program Files（Permission denied 正常，交给安装器提权）
```

## MD5 校验细节
- API 的 `integrity` 是 `md5-<base64>`，`base64.b64decode(integ[4:]).hex()` 得标准 hex MD5
- 3.8GB 文件本机 md5 约 1 分钟（8MB 分块读）
- 下载文件 size 与 API `downloadSize.value` 完全一致 + MD5 匹配 = 完整（本次实测两者都过）

## Hub 数据目录备忘
- `%APPDATA%\UnityHub\`（**Roaming**）才是 Hub 数据目录：releases.json、hubConfig.json、cloudConfig.json、downloads.json、logs/
- `%LOCALAPPDATA%\UnityHub\` 只装程序本体，日志目录为空
- Hub 区域设置无 UI 开关，区域由 IP 决定，无法手动切国际

## 🔍 更精确的根因：Hub 本体是国际版，中国配置是启动时按 IP 下发的（2026-08-16 实测）

之前以为"Hub 写死中国镜像"，实际上**Hub 安装包是国际版**，中国区域是运行时动态配置的：

1. `%APPDATA%\UnityHub\cloudConfig.json` 是 Hub 的区域配置，**全部指向中国域名**（core/identity/license/activation 都是 `unity.cn`，hub_installer_location 是 `public-cdn.cloud.unitychina.cn`）
2. Hub 每次启动从 `https://public-cdn.cloud.unity3d.com/config/` 拉取区域配置（代码里硬编码 `servicesConfigBaseUrl`，可从 `app.asar` 二进制里 grep 出），**服务器按请求 IP 判断**：中国 IP → 307 到 `public-cdn.cloud.unitychina.cn/config/` → 下发中国版 cloudConfig.json
3. 证据：`app.asar` 里 grep 全是国际域名（unity3d.com/unity.com），**没有任何 .cn 域名**；`app-update.yml` 更新源也是 `public-cdn.cloud.unity3d.com`
4. `cloudConfig.json` 的 mtime 会随 Hub 启动被覆盖（自动重新拉取）

**验证方法**：
```bash
# 直连 config 端点 → 307 重定向到中国
curl -s -o /dev/null -w "%{http_code} -> %{redirect_url}\n" "https://public-cdn.cloud.unity3d.com/config/"
# 307 -> https://public-cdn.cloud.unitychina.cn/config/

# 走代理（台湾）→ 不重定向（但 404，因为裸路径无文件）——证明台湾出口不被识别为中国区
curl -s -x http://127.0.0.1:7890 -o /dev/null -w "%{http_code}\n" "https://public-cdn.cloud.unity3d.com/config/"
# 404

# 从 app.asar 里挖 Hub 的配置端点（二进制 grep 大法）
grep -aoE "https://[a-z0-9.-]{5,60}" "/c/Program Files/Unity Hub/resources/app.asar" | sort -u | grep -iE "config|cdn|prod"
# → https://public-cdn.cloud.unity3d.com/config/  ← servicesConfigBaseUrl
```

**想让 Hub 以后走国际 CDN**：改 `%APPDATA%\UnityHub\cloudConfig.json`（先备份 `cloudConfig.json.bak`），把中国域名替换为国际域名，然后**开着代理重启 Hub**——但 Hub 启动拉配置时如果走了台湾节点，服务器会下发国际配置；如果没走代理，会覆盖回中国版。稳妥路径仍是手动下载安装包。

## cloudConfig.json 中国→国际域名映射表（2026-08-16 实测有效）

| 键 | 中国（原值） | 国际（替换为） |
|----|------------|--------------|
| core | `https://core.cloud.unity.cn` | `https://core.cloud.unity3d.com` |
| identity | `https://api.unity.cn` | `https://api.unity3d.com` |
| license | `https://license.unity.cn` | `https://license.unity3d.com` |
| activation | `https://activation.unity.cn` | `https://activation.unity3d.com` |
| portal | `https://id.unity.cn` | `https://id.unity3d.com` |
| hub_installer_location | `https://public-cdn.cloud.unitychina.cn/hub/prod/` | `https://public-cdn.cloud.unity3d.com/hub/prod/` |
| cdp-analytics | `https://cdp.cloud.unity.cn` | `https://cdp.cloud.unity3d.com` |
| analyticsOptOut | `https://api.unity.cn/...` | `https://api.unity3d.com/...` |
| genesis_api_url | `https://api.unity.cn` | `https://api.unity3d.com` |
| genesis_service_url | `https://id.unity.cn` | `https://id.unity3d.com` |
| asset_store_api | `https://packages-v2.unity.cn` | `https://packages-v2.unity.com` |
| asset_store_url | `https://assetstore.u3d.cn` | `https://assetstore.unity.com` |
| uosUrl | `https://uos.u3dcloud.cn/hub` | `https://uos.unity.cn/hub` |

python 一键替换：遍历 dict，`if isinstance(v, str): v.replace(中国前缀, 国际前缀)`，再 `json.dump` 写回（`ensure_ascii=False`）。

## ⚠️ 坑：Hub 会在后台自动安装 Visual Studio（2026-08-16 实测）

- Hub 配置 `hubConfig.json` 里 `hubDisableVisualStudioDownload=False` → 点 Install Editor 时 Hub **自动下载并安装 Visual Studio 18 Enterprise**
- 症状：`tasklist` 看到 `setup.exe` 带窗口标题 **"Visual Studio Installer"**，`%LOCALAPPDATA%\Temp\dd_setup_*.log` 刷 VS 组件日志；这会**抢占 UAC / 遮挡手动安装器窗口**
- 排查：`powershell Get-Process | Where MainWindowTitle -match 'setup|unity'` 看窗口标题，区分 VS Installer vs Unity Setup
- 手动安装器 `start "" "UnitySetup64-xxx.exe"` 没弹窗时，多半是 UAC 被 VS 安装抢占或路径权限问题

## 静默安装（手动安装器不弹窗时）

```powershell
# /S 静默 + /D= 指定目录（注意 /D 必须是最后一个参数，不带引号）
# -Verb RunAs 触发 UAC 提权；普通用户进程无法直接写 Program Files（mkdir 报 Permission denied 正常）
Start-Process -FilePath 'E:\...\UnitySetup64-6000.5.8f1.exe' -ArgumentList '/S','/D=C:\Program Files\Unity\Hub\Editor\6000.5.8f1' -Verb RunAs
```
验证进程起来了：`Get-Process | Where-Object { $_.Name -match 'UnitySetup' }` → 窗口标题显示 "unpacking data: N%" 即为解压中。装到 `C:\Program Files\Unity\Hub\Editor\<版本>\` 后 Hub 自动识别。
