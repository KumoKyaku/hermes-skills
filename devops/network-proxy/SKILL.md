---
name: network-proxy
description: Use when 翻墙代理不可用、订阅失效或 mihomo 需升级。V2free 订阅/测速/系统代理/分流/起停一体化。
priority: 70
license: MIT
metadata:
  author: 阿库娅 💧
  version: "2.0.0"
  hermes:
    tags: [proxy, v2free, clash, mihomo, subscription, gfw, china, network]
related_skills: [hermes-deployment, github-repo-management]
---

# Network Proxy

翻墙这一整套东西的统一入口：**订阅从哪来、节点哪个快、进程怎么起、流量怎么走**。
由原 `network-proxy` 与 `v2free-proxy` 合并而来（2.0.0）。

```
程序 → 127.0.0.1:7890 (mihomo) → 节点 → Internet
         │
         ├─ 分流规则：国内直连(DIRECT，不耗流量) / 境外走节点(计费) / 广告 REJECT
         └─ 订阅：V2free 面板 → 298 个节点，脚本负责登录拉取与测速
```

## 何时使用

- 访问 Google / GitHub / HuggingFace 超时、连接被重置
- 节点大面积超时、速度慢，要换一批
- 需要让浏览器 / SourceTree / pip 走代理
- 想把代理做成常驻，或反过来想彻底关掉省流量
- 某个国外 CDN 下载被踢到中国镜像（Unity 那类）

## 快速开始

前置：凭据放在 `%APPDATA%\SkillConfig\v2free-proxy\config.yaml`（不在技能目录，模板见
`config.yaml.example`）。首次使用复制模板填 email / password。

```bash
# 1. 拉最新订阅（节点挂了大半时先做这个）
python scripts/v2free_update.py update

# 2. 测速并按最快排序（需要 mihomo 在跑，update 生成的配置自带管理接口）
python scripts/v2free_update.py probe --apply

# 3. 起停与常驻
python scripts/install_autostart.py --on        # 开机自启（登录即起，隐藏窗口）
python scripts/toggle_system_proxy.py --on      # 让浏览器/桌面程序走代理

# 4. 升级二进制（订阅里出现新版才支持的协议时必须做）
python scripts/update_mihomo.py --check --proxy 127.0.0.1:7890
```

## 按场景决策

| 场景 | 做法 |
|---|---|
| 代理没跑 | 见 `references/mihomo-ops.md` 的起停与验证 |
| 能连但节点全挂 / 503 | 先 `update` 换订阅，别反复重启同一份配置 |
| 要选更快节点 | `probe --apply`，按延迟重排 |
| 浏览器要自动走 | `toggle_system_proxy.py --on` |
| SourceTree / git 报 443 失败 | **系统代理对 git 无效**，见下 |
| 想常驻但怕费流量 | `install_autostart.py --on`，常驻本身 0 消耗，见 `references/flow-rules.md` |
| 下载被 302 到 unitychina.cn | 见 `references/unity-download-china.md` |
| mihomo 启动即退出 | 配置用了新协议（anytls/xhttp），升级二进制 |

## 必须知道的六个事实

1. **Windows 系统代理只对浏览器/桌面应用有效**。git、curl、pip 都不读它，各自要单独配：
   ```bash
   git config --global http.https://github.com.proxy http://127.0.0.1:7890
   curl -x http://127.0.0.1:7890 ...      # 或 export https_proxy=...
   ```
   反过来也成立：配了 `http_proxy` 环境变量不等于浏览器能翻。

2. **常驻不耗流量**。mihomo 只是监听本地端口，没有程序连它就不产生代理流量。
   真正计费的只有命中「走节点」规则的连接；国内站点命中 `GEOIP,CN` 走 DIRECT，0 消耗。
   细节见 `references/flow-rules.md`。

3. **绝对不能让 🧱国内网络 组指向境外节点**，那等于把全部国内流量送进套餐，几十 GB 几小时见底。
   `probe --apply` 已加保护（只换节点位，`DIRECT`/`REJECT`/组名原位不动）。

4. **面板登录字段是小写** `email`/`passwd`。传 `Email`/`Password` 面板不报错，只回「邮箱不存在」，
   极易误判成账号没注册。接口细节见 `references/v2free-api.md`。

5. **mihomo 启动必须 `-d <工作目录> -f <配置路径>` 成对出现**，且路径用 Windows 原生格式。
   只给 `-d` 它会去找目录里的 `config.yaml`；MSYS 风格 `/c/...` 会让它生成空配置、节点全废。

6. **升级二进制时进程占用**：mihomo 在跑时覆盖 exe 会 PermissionError。
   先下载（走代理）→ 停进程 → `--zip` 离线安装，旧版自动备份。

## 故障速查

| 现象 | 处理 |
|---|---|
| `端口 7890` 不通 | 进程没起或配置语法错，`mihomo -t` 校验 |
| 代理通但全 503 | 节点过期，`update` + `probe` 换订阅 |
| `Can't find config` | `-f` 没给或路径是 MSYS 格式 |
| git/SSH 端口 22 超时 | 见 `references/mihomo-ops.md` 的 SSH 兜底 |
| 系统代理开了仍不通 | 浏览器长连接未重新协商，重启浏览器；或 mihomo 没在跑 |
| 二进制覆盖失败 | 进程在占用，停掉后 `--zip` 安装 |

## 技能内文件

| 文件 | 用途 |
|---|---|
| `scripts/v2free_update.py` | `show` / `update` / `probe [--apply] [--keep-top N]` |
| `scripts/update_mihomo.py` | 官方 release 升级（`--check` / `--proxy` / `--zip`） |
| `scripts/install_autostart.py` | 开机自启开关（启动文件夹 VBS，非计划任务） |
| `scripts/toggle_system_proxy.py` | 系统代理开关（HKCU，带内网 bypass） |
| `config.yaml.example` | 账号与输出路径模板 |
| `references/mihomo-ops.md` | 起停、验证、各工具挂代理、坑清单、节点过期判定 |
| `references/flow-rules.md` | 策略组结构、规则写法、流量账、如何改规则 |
| `references/v2free-api.md` | 面板接口、字段大小写、Cookie 行为 |
| `references/site-compatibility.md` | 各站点直连/代理的实测矩阵 |
| `references/unity-download-china.md` | Unity 下载被 GEO 重定向的完整排查 |
| `README.md` / `DESIGN.md` / `CHANGELOG.md` | 教程 / 设计取舍 / 变更记录 |

## 安全边界

- **不执行订阅或站点下载来的任何可执行文件**，只读 yaml/json 文本
- mihomo 只从 GitHub 官方 release（`MetaCubeX/mihomo`）取，不用机场提供的"客户端"
- 凭据、订阅 token、Cookie 全部落在配置目录，不进技能目录、不进 git
- 不要为了绕开问题去删配置里的节点：被 `proxy-groups` 引用的节点删掉会让整份配置加载失败
