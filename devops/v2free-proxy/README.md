# v2free-proxy

维护 V2free 机场翻墙栈的技能：面板订阅 → Clash/Meta 配置 → 节点测速筛选 → mihomo 二进制升级。

**当前版本：1.2.0**

## 它解决什么

机场订阅会变（换域名、换 token、换节点协议），节点质量会飘（同一批节点今天快明天挂），
mihomo 二进制也需要跟着协议升级。每次手动登录网页复制订阅链接、再粘贴到配置文件，既慢又容易出错。

这个技能把这些动作固化成脚本：一条命令拉最新订阅，一条命令测出哪 141 个节点还活着，
再一条命令把最快的那批排到选择组最前面。

## 安装

技能本身放在 `~/.agents/skills/devops/v2free-proxy/`（Hermes 与 Codex 共用）。

唯一需要手工做的一步是放凭据：

```bash
# Windows
mkdir -p "$APPDATA/SkillConfig/v2free-proxy"
cp config.yaml.example "$APPDATA/SkillConfig/v2free-proxy/config.yaml"
# 然后编辑 config.yaml，填 email 与 password
```

凭据目录可用环境变量覆盖：`V2FREE_PROXY_CONFIG_DIR=/path/to/dir`。

## 用法

```bash
python scripts/v2free_update.py show     # 账号状态：流量、到期
python scripts/v2free_update.py update   # 拉订阅，写到输出目录
python scripts/v2free_update.py probe    # 测延迟，输出排序表
python scripts/v2free_update.py probe --apply          # 按延迟重排配置
python scripts/v2free_update.py probe --apply --keep-top 30   # 顺便裁到 30 个

python scripts/update_mihomo.py --check --proxy 127.0.0.1:7890        # 看有没有新版
python scripts/update_mihomo.py --proxy 127.0.0.1:7890               # 下载并安装
python scripts/update_mihomo.py --zip /path/to/mihomo.zip            # 离线安装（代理已停时）
```

输出目录默认 `%USERPROFILE%\OneDrive\翻墙\v2free`，配置里可改：

| 文件 | 说明 |
|---|---|
| `clash.yaml` | 给 mihomo 用（已注入 `external-controller`） |
| `clash_raw.yaml` | 订阅原文，纯净副本 |
| `sub_meta.json` | 本次更新的账号摘要、token、节点数 |
| `recommend.txt` | 延迟排序，`probe` 生成 |

## 后台常驻

```bash
python scripts/install_autostart.py --on       # 开机自启（Windows 启动文件夹）
python scripts/install_autostart.py --off      # 取消
python scripts/install_autostart.py --status   # 检查
```

**常驻不耗流量**：mihomo 只是监听 `127.0.0.1:7890`，没有程序连它就不产生任何代理流量。
只有命中「走节点」规则的连接才计入套餐；国内站点命中 `GEOSITE,CN` / `GEOIP,CN` 会走 DIRECT 直连。

`♻️自动选择` 组是 url-test，`interval: 86400`（每天一次），开销约 1 MB/天。
真正会爆流量的是「🧱国内网络」组被指向境外节点——脚本已加保护，只换节点位不动内置项。

## 系统代理（浏览器自动走代理）

```bash
python scripts/toggle_system_proxy.py --on      # 开启
python scripts/toggle_system_proxy.py --off     # 关闭
python scripts/toggle_system_proxy.py --status
```

只改当前用户的 Internet Settings，无需管理员；自带内网 bypass 列表。
开启后国内站点仍然直连（不耗套餐），只有境外流量进节点。
已经开着的浏览器建议重启一次页面，长连接不会自动切到代理。

## 升级二进制时的顺序

mihomo 运行时二进制被占用，Windows 无法覆盖，所以：

1. 代理还活着时：`update_mihomo.py --proxy 127.0.0.1:7890`（会自动下载并留存 zip）
2. 停掉 mihomo 进程
3. `update_mihomo.py --zip <留存的 zip 路径>`

旧版本会自动备份成 `mihomo.exe.bak.<时间戳>`，回滚直接改名。

## 排障

| 现象 | 处理 |
|---|---|
| `邮箱不存在` | 登录字段必须是**小写** `email`/`passwd`，见 `references/panel-api.md` |
| 订阅内容不是 yaml | 删 `%APPDATA%\SkillConfig\v2free-proxy\cookies.txt` 重新 `update` |
| `probe` 连不上 API | mihomo 未运行，或 `clash.yaml` 里没有 `external-controller` |
| 存活率很低 | 机场整体故障，换镜像域名（`w1.xmoney.top` / `cdn.xmoney.top` / `v2free.net`）后重试 |
| 覆盖二进制失败 | mihomo 还在跑，先停进程再用 `--zip` |

## 相关技能

- `network-proxy` — 起停 mihomo、给 curl/git/pip/浏览器挂代理
