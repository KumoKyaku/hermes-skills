---
name: network-proxy
description: Use when network access is blocked (GFW, corporate firewall) — start a proxy tunnel and route traffic through it.
version: 1.0.0
author: 阿库娅 💧
tags: [proxy, network, clash, mihomo, china, firewall, bypass]
related_skills: [hermes-deployment, github-repo-management]
---

# Network Proxy

Use a local proxy (mihomo/Clash) when the Great Firewall or corporate firewall blocks outbound connections to Google, GitHub, HuggingFace, or other external services.

## The Problem

From mainland China, many foreign services are unreachable:
- `github.com`, `google.com`, `huggingface.co`, `pypi.org` → TCP timeouts
- `api.openai.com`, `anthropic.com` → blocked
- `raw.githubusercontent.com` → sometimes works, sometimes not
- `api.github.com` → usually works (not always)

Attempting a direct connection fails silently or hangs until timeout.

## Solution Architecture

```
Agent (you)  →  localhost:7890  →  mihomo/Clash  →  VPN/VLESS/Hysteria2  →  Internet
                     ↑
            Clash config with 100+ proxy nodes
            Auto-selects fastest node
```

The proxy runs as a background daemon on Windows, exposing HTTP/SOCKS5 on `127.0.0.1:7890`.

## Prerequisites

- mihomo (Clash Meta) binary — typically under `v2rayN/bin/mihomo/mihomo.exe`
- A valid Clash config `.yaml` with working proxy nodes
- Config typically in `OneDrive/翻墙/` or a similar path

Check via:
```bash
find ~/OneDrive -name "mihomo.exe" 2>/dev/null
find ~/OneDrive -name "*.yaml" 2>/dev/null | head -5
```

## Starting the Proxy

### Step 1: Kill any existing proxy processes
```bash
taskkill //F //IM mihomo.exe 2>/dev/null
taskkill //F //IM clash.exe 2>/dev/null
taskkill //F //IM FlClashCore.exe 2>/dev/null
```

### Step 2: Start mihomo in the background
```bash
terminal(
  background=true,
  command='"/path/to/mihomo.exe" -d "/path/to/workdir" -f "/path/to/config.yaml"'
)
```

The `-d` flag sets the working directory (for cache/rules); `-f` points to the config.

> ⚠️ **路径必须用 Windows 原生格式（`C:\...`），不要用 MSYS 格式（`/c/...`）**（2026-08-09 实测）：
> git-bash 里执行 `mihomo.exe -d "$(dirname "$CONF")" -f "$CONF"`（MSYS 路径）时，mihomo 报
> `Can't find config, create a initial config file`，直接创建空配置、节点全失效（表现为直连/超时）。
> 改成 Windows 原生路径后正常：
> ```bash
> terminal(background=true, command='"/c/Users/Sun47/OneDrive/翻墙/v2rayN-windows-64/bin/mihomo/mihomo.exe" -d "C:\\Users\\Sun47\\OneDrive\\翻墙" -f "C:\\Users\\Sun47\\OneDrive\\翻墙\\Clash_1777610321.yaml"')
> ```
> 启动后验证：`netstat -ano | grep 7890` 有 LISTEN + `curl -x http://127.0.0.1:7890 https://www.google.com` 返回 200。

### Step 3: Verify the proxy is running
```bash
# Check process
ps aux | grep mihomo

# Check port responds
curl -sS --connect-timeout 5 -o /dev/null -w "%{http_code}" http://127.0.0.1:7890
# Expect: 400 (proxy is up, just not a valid HTTP request)

# Test actual proxying
curl -sS --connect-timeout 10 -x http://127.0.0.1:7890 -o /dev/null -w "HTTP:%{http_code} Time:%{time_total}s" https://www.google.com
# Expect: HTTP:302 (redirect to homepage) in under 2s
```

## Using the Proxy

### curl
```bash
# Single request
curl -x http://127.0.0.1:7890 https://blocked-site.com

# Or via env vars
export http_proxy=http://127.0.0.1:7890
export https_proxy=http://127.0.0.1:7890
export all_proxy=socks5://127.0.0.1:7890
curl https://blocked-site.com
```

### Python / uv pip
```bash
# Install packages via proxy
uv pip install some-package --proxy http://127.0.0.1:7890
pip install some-package --proxy http://127.0.0.1:7890

# Or set env before install
export HTTP_PROXY=http://127.0.0.1:7890
export HTTPS_PROXY=http://127.0.0.1:7890
```

### Git

**git 不读 Windows 系统代理**：libcurl 只看 `http_proxy` 环境变量和 git 自己的配置。所以即使浏览器
已经能翻（系统代理已开），SourceTree / 命令行 git 照样报
`Failed to connect to github.com port 443`。

按 URL 精确配置，不影响 gitee/内网 git 服务：

```bash
# 只让 GitHub 走代理（推荐）
git config --global http.https://github.com.proxy http://127.0.0.1:7890
git config --global http.https://codeload.github.com.proxy http://127.0.0.1:7890

# 查看 / 撤销
git config --global --get-regexp proxy
git config --global --unset http.https://github.com.proxy
```

代价：代理没开时 GitHub 操作会失败。我们的 mihomo 已做开机自启，通常不需要担心；
确实要临时直连就 `--unset` 或改用 SSH remote（`git@github.com:user/repo.git` 走 22 端口，
国内一般可通，不受代理影响）。

粗粒度写法（会影响所有 https 仓库，只在必要时用）：

```bash
git config --global http.proxy http://127.0.0.1:7890
git config --global https.proxy http://127.0.0.1:7890

# 单次临时
git -c http.proxy=http://127.0.0.1:7890 clone https://github.com/...
```

### Browser / Hermes tools
The Hermes browser tools use Playwright under the hood. Playwright respects the system proxy settings. If the proxy is configured as the system proxy (via Windows proxy settings), it works transparently.

## Detection Flow

When you encounter a network timeout or unreachable host, check:

1. **Is it actually blocked?** Try the same URL without proxy first:
   ```bash
   curl -sS --connect-timeout 5 -o /dev/null -w "%{http_code}" https://blocked-site.com
   ```

2. **Is the proxy already running?**
   ```bash
   ps aux | grep -i mihomo
   curl -sS --connect-timeout 3 -o /dev/null http://127.0.0.1:7890
   ```

3. **Is the config valid?** Check the config file for basic structure:
   ```bash
   head -5 /path/to/config.yaml
   # Should show: mixed-port, mode, proxies list
   ```

4. **Start the proxy** if not running, retry with `-x http://127.0.0.1:7890`.

## 订阅维护

节点全挂、订阅过期、要换更快节点时，不要在这里手改配置——用 `v2free-proxy` 技能：

```bash
python scripts/v2free_update.py update        # 拉最新订阅到 OneDrive/翻墙/v2free/clash.yaml
python scripts/v2free_update.py probe --apply # 测延迟并按最快排序
```

那个技能负责凭据、订阅 token、节点筛选与 mihomo 二进制升级；本技能负责用生成好的配置起停进程。

## Common Pitfalls

1. **Port conflict**: Another service on 7890. Check with `netstat -ano | grep 7890` or `lsof -i :7890`.

2. **mihomo started but no core process**: mihomo exits immediately if the config has syntax errors. Check the config:
   ```bash
   mihomo.exe -d /tmp -f config.yaml -t   # -t = test config only
   ```
   This validates the config without starting the proxy.

3. **`-d` WITHOUT `-f` expects `config.yaml`**: When using only `-d /path/to/dir`, mihomo looks for `config.yaml` *inside* that directory. If your config file has a different name (e.g. `Clash_1777610321.yaml`), mihomo fails with "Can't find config, create a initial config file". Always use `-d <workdir> -f <config_path>` together to specify both the working directory and the config file explicitly.

4. **Proxy works for curl but not for browser**: Browsers don't respect `http_proxy` env vars. Configure system proxy in Windows Settings → Network → Proxy, or install a proxy-switching browser extension. 反过来也成立：**Windows 系统代理对 git / curl / 多数命令行工具无效**，它们只认环境变量或自身配置——git 需要单独配，见上文 Git 一节。

5. **Git push via HTTPS fails**: Use SSH instead (`git@github.com:user/repo.git`), or set git's HTTP proxy:
   ```bash
   git config --global http.proxy http://127.0.0.1:7890
   ```

6. **FlClash GUI vs mihomo CLI**: FlClash is a GUI wrapper that manages mihomo internally. It's harder to control programmatically. Prefer the standalone mihomo binary directly.

7. **git-bash 下 taskkill 的斜杠**：这里 MSYS 路径转换是关闭的，用 `taskkill /F /IM mihomo.exe` 直接可用；写成 `//F` 反而报「无效参数」。杀进程前先确认不是自己要用的那个实例。

8. **旧版 mihomo 加载新协议配置会直接退出**：订阅里出现 `anytls`、`xhttp-opts` 等新字段时，旧二进制启动即失败（日志里没有 error 也会退出）。用 `v2free-proxy` 的 `scripts/update_mihomo.py` 升级，不要在配置里删节点绕过去。

## Proxy Node Expiry Detection

**Critical pattern**: If all nodes in the config have labels like `不限流量【不保证可用】` (unlimited traffic, availability not guaranteed), they are shared/free-tier nodes with high probability of being expired or rate-limited.

### Symptom: 503 Service Temporarily Unavailable

If mihomo starts successfully (port 7890 is LISTENING) but all proxied requests return `503` (even simple HTTP sites like `httpbin.org`):

1. **The nodes are probably expired.** The `-t` config test will pass, but no node actually routes traffic.
2. **Possible causes:**
   - The subscription URL hasn't been updated in months
   - The nodes are free-test nodes that have hit their time limit
   - The upstream VPN server is down
3. **Quick diagnostic:**
   ```bash
   # 1. Check if the proxy itself is responding
   curl -sS -o /dev/null -w "%{http_code}" http://127.0.0.1:7890
   # Expect: 400 (mihomo running)
   
   # 2. Try a basic HTTP site through proxy
   curl -x http://127.0.0.1:7890 -sS --max-time 10 http://httpbin.org/ip
   # Expect: {"origin": "..."} (OK) or 503 (nodes dead)
   
   # 3. Try an HTTPS site
   curl -x http://127.0.0.1:7890 -sS --max-time 10 https://www.google.com 2>&1 | head -5
   # 503 = all proxy nodes likely expired
   ```
4. **If confirmed dead**, report to user and do NOT retry. Don't burn 50G of monthly traffic on dead-end proxy attempts. Skip to alternative approaches (direct access where possible).

### What to do when proxy is dead

1. **Don't keep restarting** — the config is the same, the nodes are the same. Restart won't fix expired nodes.
2. **Use direct alternatives** — Chinese Bing (cn.bing.com), Baidu, Sogou for searches; raw.githubusercontent.com may work direct for GitHub-hosted files.
3. **Report to user** — 节点过期就换订阅，交给 `v2free-proxy` 技能重新拉取；不要反复重试同一份配置。
4. **Don't waste monthly traffic** — don't loop trying to connect. 50G/month is limited.
5. **If working for HTTP but failing for HTTPS**, the node might only support HTTP routing. This is rare — most failures are node-side.

## CDN GEO-Redirect Bypass (域名级强制节点)

**症状**：某个国外 CDN 的下载在直连/代理下都失败，报 "Validation Failed"、404 或 XML 错误（如 Unity Hub 下载新版编辑器失败）。

**诊断**：跟随重定向链，看 CDN 是否按出口 IP 把你导向中国镜像：
```bash
curl -sI -D - -o /dev/null https://download.unity3d.com/.../UnitySetup64-xxx.exe
# 若看到: 302 → Location: https://download.unitychina.cn/... → 就是 GEO 重定向
```
被重定向后中国镜像可能缺最新文件 → 阿里云 OSS 返回 `NoSuchKey` XML 错误（不是文件！）。

**根因**：CDN（Akamai 等）根据出口 IP 的地理位置做 GEO 路由。中国出口（**包括香港节点**）被导向中国镜像；部分海外节点（实测台湾）不被重定向。

**修复**：给 Clash 配置注入域名级规则，强制该域名走特定节点：
```yaml
# rules: 锚点后第一行插入（备份配置再改！）
 - DOMAIN-SUFFIX,unity3d.com,🇹🇼 台湾4h
```
然后重启 mihomo（kill + 重新 background 启动），用 `process log` 确认匹配：
```
[TCP] ... --> download.unity3d.com:443 match Match using 🐟境外网站[🇹🇼 台湾4h]
```
**验证**：`curl -sL -x http://127.0.0.1:7890 -r 0-5242880 <url>` 应返回 **206 + MZ 文件头**（真实文件），而非 XML 错误。

**节点选择经验**：同一条线路上，香港节点可能仍被 Akamai 判为中国区，**台湾节点实测可绕过**。如果台湾慢，可逐个试其他海外节点（美国/日本/新加坡），用 `-r` range 请求快速测哪个返回 206 而非 302/404。

> ⚠️ **重要：改规则 + 设系统代理只对"直接访问国际 CDN 的下载器"有效。** 若下载失败的应用（如 Unity Hub）自身写死中国镜像域名（`download.unitychina.cn` / `public-cdn.cloud.unitychina.cn`），它压根不请求国际 CDN，走代理也白搭——错误会从 "Validation Failed" 变成 404。此时唯一可靠路径是：**绕开该应用，用 curl 走代理手动下载完整文件 + 校验 + 手动安装**。
>
> 🔍 **进阶根因**（2026-08-16）：这类应用本体可能是国际版，但**启动时按出口 IP 从硬编码 config 端点（如 `public-cdn.cloud.unity3d.com/config/`）动态下发区域配置**（`%APPDATA%\<app>\cloudConfig.json` 全是 .cn 域名，每次启动被覆盖重拉）。验证：直连 config 端点看是否 307 → 中国镜像；走代理（台湾）则不重定向。可改 cloudConfig.json 中国→国际域名映射（先备份）再开代理重启应用，但应用可能自动覆盖回中国版——兜底仍手动下载安装。

详见 `references/unity-download-china.md`（Unity 专属：API、URL 结构、Hub 强制中国镜像的完整排查、cloudConfig 区域机制 + 13 项域名映射表、手动下载/MD5 校验/静默安装流程、Hub 自动装 VS 的坑）。

## Reference Files

- `references/site-compatibility.md` — detailed matrix of which sites work direct, via proxy, or not at all. Check this first when planning which approach to use.
- `references/unity-download-china.md` — Unity 编辑器下载失败排查：Unity releases API、安装包 URL 结构、Akamai GEO 重定向 + 中国镜像 NoSuchKey、Clash 规则注入修复、**Hub 强制中国镜像的陷阱 + 手动下载/校验/安装的最终流程**。

## Verification Checklist

- [ ] mihomo process running (check `ps aux | grep mihomo`)
- [ ] Port 7890 responds (check `curl http://127.0.0.1:7890`)
- [ ] HTTP sites reachable via proxy (`curl -x http://127.0.0.1:7890 http://httpbin.org/ip`)
- [ ] GitHub SSH works (fallback when proxy is blocked: `ssh -T git@github.com`)
- [ ] `http_proxy` / `https_proxy` env vars set (or use `-x` per-call)

> ⚠️ **Known limitation**: The current proxy exit IP (120.230.118.160) is **blocked by GitHub** and triggers **Google captcha**. Do not rely on the proxy for GitHub API/web access or Google searches. See `references/site-compatibility.md` for alternatives.
