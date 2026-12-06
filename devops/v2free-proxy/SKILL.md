---
name: v2free-proxy
description: Use when 翻墙节点失效、需要更新 V2free 机场订阅，或维护 mihomo/Clash 配置与二进制。登录面板拉订阅、测延迟选节点、生成可用配置。
priority: 60
license: MIT
metadata:
  author: 阿库娅 💧
  version: "1.2.0"
  hermes:
    tags: [proxy, v2free, clash, mihomo, subscription, gfw, china]
related_skills: [network-proxy]
---

# V2free Proxy

维护 V2free 机场这一套翻墙栈：面板订阅 → Clash/Meta 配置 → 节点延迟筛选 → mihomo 二进制更新。

**只管数据与配置。** 起停代理进程、系统代理设置、各工具如何走代理，见 `network-proxy` 技能。

## 何时使用

- 翻墙工具连不上、节点大面积超时（多为订阅过期或节点全挂）
- 需要换一批更快/更新的节点
- 机场换了域名或账号，或要重新登录
- 要把 mihomo 升级到新版本（新协议如 anytls 需要新版本才支持）

## 前置：一次性配置

凭据放在**技能目录之外**的配置文件，不写进 SKILL.md、不写进脚本：

```
%APPDATA%\SkillConfig\v2free-proxy\config.yaml
```

首次使用：

```bash
mkdir -p "$APPDATA/SkillConfig/v2free-proxy"
cp "<本技能>/config.yaml.example" "$APPDATA/SkillConfig/v2free-proxy/config.yaml"
# 编辑 config.yaml 填 email / password
```

配置目录可用环境变量 `V2FREE_PROXY_CONFIG_DIR` 覆盖；其余字段含义见 `config.yaml.example` 注释。

## 快速开始

脚本路径相对本技能目录，调用时用当前 Python 解释器执行：

```bash
# 1. 看账号状态（流量 / 到期），顺带验证凭据是否有效
python scripts/v2free_update.py show

# 2. 拉最新订阅，写入输出目录（默认 %USERPROFILE%\OneDrive\翻墙\v2free\clash.yaml）
python scripts/v2free_update.py update

# 3. 测节点延迟，输出推荐列表（需要 mihomo 正在运行并带 external-controller）
python scripts/v2free_update.py probe

# 4. 按延迟重排配置，让选择组的首选指向最快节点
python scripts/v2free_update.py probe --apply

# 5. 只保留最快的 30 个节点（配合 --apply）
python scripts/v2free_update.py probe --apply --keep-top 30
```

`update` 的产物：

| 文件 | 用途 |
|---|---|
| `clash.yaml` | 给 mihomo 用的配置（已注入 `external-controller`） |
| `clash_raw.yaml` | 订阅原文，保持纯净，便于 diff 面板是否改了格式 |
| `sub_meta.json` | 本次更新的账号摘要 + token + 节点数 |
| `recommend.txt` | `probe` 生成的延迟排序表 |

## 开机自启与流量

常驻（Windows 启动文件夹，不用计划任务）：

```bash
python scripts/install_autostart.py --on      # 安装
python scripts/install_autostart.py --off     # 取消
python scripts/install_autostart.py --status  # 查看
```

不用 `schtasks` 的原因见 Pitfalls：计划任务上下文网络受限。启动文件夹在用户登录会话内运行，
由 VBS 隐藏窗口拉起，不闪黑框。脚本必须存成 UTF-16 LE + BOM，否则路径里的中文会变乱码。

流量账（用户最关心）：

| 项 | 消耗 |
|---|---|
| mihomo 常驻但不使用 | **0**（只是监听本地端口） |
| 国内流量 | **0**（命中 `GEOSITE,CN` / `GEOIP,CN` → 🧱国内网络 → 首选 🎯不用代理 = DIRECT） |
| 国外流量 | 按节点倍率计入套餐（0.5～1.0 倍） |
| ♻️自动选择 的 url-test | 每天一次（`interval: 86400`），162 节点各一次探测，约 1 MB/天 |

**最危险的一种错配**：把 🧱国内网络 组的首选换成境外节点，等于把全部国内流量送进套餐，
几十 GB 几小时见底。`probe --apply` 的排序逻辑已经保护这一点——只交换节点成员的位置，
`DIRECT` / `REJECT` / 其它组名原位不动。

验证分流是否真的正确：

```bash
curl -x http://127.0.0.1:7890 https://www.baidu.com -o /dev/null
# 然后在 mihomo 日志里找这一行，必须是 DIRECT：
#   --> www.baidu.com:443 match GeoSite(CN) using 🧱国内网络[DIRECT]
```

## 系统代理

让浏览器和桌面程序自动走代理，不用每条命令手动加 `-x`：

```bash
python scripts/toggle_system_proxy.py --on      # 开启
python scripts/toggle_system_proxy.py --off     # 关闭
python scripts/toggle_system_proxy.py --status  # 查看当前指向
```

- 只改 `HKCU\...\Internet Settings`，不需要管理员，不碰 HKLM
- 自动写入内网 bypass（`localhost;127.*;10.*;172.16-31.*;192.168.*;<local>`），
  否则访问路由器后台和局域网共享会绕远路
- 改完调 `InternetSetOption(SETTINGS_CHANGED/REFRESH)` 通知系统，新连接立刻生效；
  **已经跑着的浏览器建议重启一次**（长连接不会重新协商代理）
- 开启后国内流量依然命中 `GEOIP,CN → DIRECT`，**不消耗套餐**

验证系统代理是否真的接管了（curl 不读 Windows 系统代理，要用 PowerShell 做对照）：

```bash
python scripts/toggle_system_proxy.py --off
powershell -c "Invoke-WebRequest https://www.google.com/generate_204 -UseBasicParsing"  # 应失败
python scripts/toggle_system_proxy.py --on
powershell -c "Invoke-WebRequest https://www.google.com/generate_204 -UseBasicParsing"  # 应 204
```

## 标准工作流

关键步骤按 Plan-Validate-Execute 来，不要跳步：

1. **Plan** — `show` 确认账号还活着、流量够；确认输出目录里已有旧配置可回滚
2. **Fetch** — `update` 拉订阅；比对节点总数是否骤降（面板改结构或欠费会这样）
3. **Validate** — `probe` 看存活率；存活率 < 30% 说明机场整体故障，换镜像域名或等一会儿再试
4. **Execute** — `probe --apply` 重排，然后重启 mihomo 让新配置生效
5. **Verify** — 重启后用代理打一次 `generate_204` 与被墙站点，确认出口 IP 变了

重排前先备份：`cp clash.yaml clash.yaml.bak`。脚本只改 `proxies` 顺序和组内顺序、不删节点，但保留后路总没错。

## 必须知道的事实

- **面板登录字段是小写** `email` / `passwd` / `agree` / `code` / `remember_me`。传成 `Email`/`Password` 面板不报错，只回「邮箱不存在」——极易误判成账号没注册。
- 订阅 token 在用户中心页的 `/link/<token>` 里，脚本自动提取。**token 等同账号凭据**，不要贴到聊天、提交到仓库。
- `clash=2` 是 Clash.Meta 优化版（带 `xhttp-opts`、`anytls`、`hysteria2` 等字段），`clash=0` 是通用版，`clash=pro` 是另一个变体。默认用 `2`。
- 订阅里节点名自带倍率与用途标记，例如 `VIP88-0.8倍率`、`bt下载`、`不限流量【不保证可用】`。**BT 节点不要用于常规翻墙**，会走额外计费/限速通道。
- `不限流量【不保证可用】` 这类节点通常真的不可用，过滤规则默认已排除"BT/过期/官网"关键词，可在配置里继续加。

## 常见故障

| 现象 | 原因 | 处理 |
|---|---|---|
| `登录失败：邮箱不存在` | 字段名大写成 `Email`/`Password`，或账号真的不存在 | 检查脚本版本；用 `show` 验证 |
| 订阅下载 200 但内容不是 yaml | token 失效或面板要求重新登录 | 删掉配置目录的 `cookies.txt` 重跑 `update` |
| `probe` 报连不上 RESTful API | mihomo 没跑，或配置里没有 `external-controller` | 用 `update` 生成的新 `clash.yaml` 重启 mihomo |
| 存活率极低但账号正常 | 面板节点整体故障 / 本地网络对特定机房不友好 | 换镜像域名，或隔几小时再测 |
| mihomo 启动即退出 | 配置里有当前版本不支持的协议（如旧版遇到 `anytls`） | 用 `scripts/update_mihomo.py` 升级二进制 |

## 安全边界

- **不执行订阅或站点下载来的任何可执行文件**。只读取 yaml/json 文本。
- mihomo 二进制只从 GitHub 官方 release 获取（`MetaCubeX/mihomo`），不用机场站点提供的"客户端"。
- 凭据、token、Cookie 全部落在配置目录，不进入技能目录、不进入 git。

## 技能内文件

| 文件 | 说明 |
|---|---|
| `config.yaml.example` | 配置模板，复制到 `%APPDATA%\SkillConfig\v2free-proxy\` 后填写 |
| `scripts/v2free_update.py` | 登录 / 拉订阅 / 测延迟 / 重排，四合一 |
| `scripts/update_mihomo.py` | 从 GitHub 官方 release 升级 mihomo（走代理下载） |
| `references/panel-api.md` | 面板接口、字段、已知坑的详细记录 |
| `README.md` | 使用教程与版本号 |
| `DESIGN.md` | 设计取舍 |
| `CHANGELOG.md` | 变更记录 |
