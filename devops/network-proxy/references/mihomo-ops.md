# mihomo 运维手册

进程起停、配置校验、各工具怎么挂代理、故障判定。分流规则与流量计算见 `flow-rules.md`。

## 起停

```bash
# 停
taskkill /F /IM mihomo.exe        # git-bash 里就是 /F，写成 //F 反而报「无效参数」
taskkill /F /IM clash.exe 2>/dev/null
taskkill /F /IM FlClashCore.exe 2>/dev/null

# 起（后台）
terminal(background=true, command='"<mihomo.exe>" -d "<工作目录>" -f "<配置.yaml>"')
```

`-d` = 工作目录（放 GeoIP.dat / cache.db），`-f` = 配置文件。**两个必须成对**。

> ⚠️ 路径必须 Windows 原生格式（`C:\...`）。用 MSYS 风格 `/c/...` 时 mihomo 报
> `Can't find config, create a initial config file`，生成空配置、节点全失效（表现为直连/超时）。
> 只给 `-d` 不给 `-f` 时，它会在该目录里找名叫 `config.yaml` 的文件。

## 验证三层

```bash
# 1. 进程在
tasklist /FI "IMAGENAME eq mihomo.exe"

# 2. 端口在监听（400 = 代理活着，只是不是合法 HTTP 请求）
curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:7890

# 3. 真能翻（204 才算通）
curl -s -o /dev/null -w "%{http_code}" -x http://127.0.0.1:7890 https://www.google.com/generate_204
```

配置语法单独校验（不启动代理）：

```bash
"<mihomo.exe>" -d "<workdir>" -f "<config.yaml>" -t
```

## 重启时的自杀式陷阱（重要）

Agent 自己的流量也走 127.0.0.1:7890。**停掉 mihomo 的同一瞬间，自己就断网了**——后续那条「启动」命令
根本发不出去，结果是"停完就再也没起来"，只留一个还指向死端口的系统代理，表现为全网 Connection failed。

规则：

1. **停和起必须写在同一条命令里**，中途不允许有第二次工具调用。
2. 起用分离进程，不要靠 shell 子进程（父进程退出会带走它）：
   ```powershell
   # 一条命令完成重启（VBS 已在 Startup 目录，直接复用它的启动参数）
   Stop-Process -Name mihomo -Force -ErrorAction SilentlyContinue
   Start-Sleep -Seconds 1
   Start-Process wscript.exe -ArgumentList '"C:\Users\<user>\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Startup\mihomo-autostart.vbs"' -WindowStyle Hidden
   Start-Sleep -Seconds 4
   (Test-NetConnection 127.0.0.1 -Port 7890 -WarningAction SilentlyContinue).TcpTestSucceeded
   ```
3. **先 `-t` 校验配置再重启**：配置有语法错时重启 = 主动断网，且没有回滚窗口。
4. 只要 `ProxyEnable=1` 而 7890 没在听，就是这种状态：先把 mihomo 拉起来，再谈配置对不对。
5. 重启后 `Get-Process mihomo` 看到**两个实例**说明有残留启动器又拉了一份；只有持有 7890/9090 的那份有用，
   其余（端口没抢到）直接 `Stop-Process`，否则以后分不清谁在干活。
6. Unity 这类按 GEO 分流的站点，可以把域名规则直接指到固定节点
   （`- DOMAIN-SUFFIX,unity.com,🇺🇸 美国06-VIP88-0.5倍率`），节点名必须与 `proxies:` 里的 `name` 完全一致，
   含 emoji 和空格也不用加引号。验证走没走该节点：请求时抓 `/connections` 看 `chains`。

## 各工具怎么挂代理

| 工具 | 方式 |
|---|---|
| curl | `curl -x http://127.0.0.1:7890 <url>`，或 `export https_proxy=http://127.0.0.1:7890` |
| pip / uv | `pip install x --proxy http://127.0.0.1:7890` / `uv pip install x --proxy ...` |
| git | `git config --global http.https://github.com.proxy http://127.0.0.1:7890` |
| 浏览器 / 桌面应用 | `scripts/toggle_system_proxy.py --on`（写 HKCU Internet Settings） |
| Hermes 内置浏览器工具 | Playwright 跟随系统代理，开了系统代理就透明生效 |
| SSH（git@github.com） | 走 22 端口，一般不需要代理；被墙时用 https remote 或 `ProxyCommand` |

**git 不读系统代理**是最高频的误解：libcurl 只认 `http_proxy` 环境变量和 git 自己的配置。
浏览器能翻、SourceTree 却报 `Failed to connect to github.com port 443`，就是这个原因。

按 URL 精确配置比全局 `http.proxy` 更好——只让 GitHub 走代理，gitee / 内网 git 服务不受影响：

```bash
git config --global http.https://github.com.proxy http://127.0.0.1:7890
git config --global http.https://codeload.github.com.proxy http://127.0.0.1:7890
git config --global --get-regexp proxy       # 查看
git config --global --unset http.https://github.com.proxy
```

代价：代理没开时 GitHub 的 https 操作会失败。mihomo 已做开机自启，通常无需担心；
临时直连就 `--unset`，或把 remote 换成 SSH（`git@github.com:user/repo.git`）。

## 节点过期判定

**特征**：配置里全是 `不限流量【不保证可用】` 这类共享/免费节点的标签。

**症状**：mihomo 起来了、7890 也在听，但所有经代理的请求回 `503`（连 `httpbin.org/ip` 都 503）。

**判定**：

```bash
curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:7890              # 400 = 进程在
curl -x http://127.0.0.1:7890 -sS --max-time 10 http://httpbin.org/ip     # 503 = 节点死
curl -x http://127.0.0.1:7890 -sS --max-time 10 https://www.google.com -o /dev/null -w "%{http_code}"
```

**处理**：不要重启（同一份配置 = 同一批死节点）。跑 `scripts/v2free_update.py update`
换订阅，再 `probe` 看存活率。存活率 < 30% 说明机场整体故障，换镜像域名或等几小时。

## 常见坑

1. **端口冲突**：`netstat -ano | grep 7890` 看谁占了。
2. **`-t` 通过但连不上**：配置语法没问题，是节点侧故障，按上面「节点过期判定」走。
3. **代理通但浏览器不通**：浏览器不读 `http_proxy`，要开系统代理；反过来 git 不读系统代理。
4. **旧版 mihomo 遇新协议直接退出**：订阅里出现 `anytls`、`xhttp-opts` 时，旧二进制启动即失败
   （日志里甚至没有 error）。用 `scripts/update_mihomo.py` 升级，不要删节点绕过。
5. **FlClash 之类 GUI**：内部包着 mihomo，但程序化控制困难，优先用独立内核二进制。
6. **系统代理开了但应用仍直连**：已建立的长连接不会重新协商，重启该应用（浏览器尤其）。

## 验证清单

- [ ] 进程在（`tasklist`）
- [ ] 7890 返回 400
- [ ] `generate_204` 返回 204
- [ ] 国内站点走 DIRECT（mihomo 日志里找 `match GeoSite(CN) using 🧱国内网络[DIRECT]`）
- [ ] 需要的工具各自配了代理（git / pip / 系统代理）
