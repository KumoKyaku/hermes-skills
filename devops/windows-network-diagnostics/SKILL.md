---
name: windows-network-diagnostics
description: "Diagnose Windows network issues: IP jumps, 169.254, drops."
version: 1.0.0
author: 阿库娅 💧
tags: [windows, network, wifi, diagnostics, dhcp, intel]
---

# Windows Network Diagnostics

触发：IP 跳变/预期 IP 不符、169.254.x.x (APIPA)、WiFi 周期性掉线（用户说"断开重连才正常"）、连不上网、网关/DNS 问题。

## 诊断流程（按顺序，每步都跑真实命令，别信截图）

### 1. 拿当前真实状态
用户贴的 ipconfig 截图可能是旧状态。先跑两条对照：
```bash
netsh interface ipv4 show config            # "配置意图": DHCP开关 + 静态IP + 网关
ipconfig /all | iconv -f GBK -t UTF-8       # "实际生效": 首选IP
```
判读：**169.254.x.x (APIPA) 只在 DHCP 模式出现**，纯静态配置永远不会有。截图是 APIPA 但 netsh 显示静态 → 截图是 DHCP 时代的旧图，问题可能已自愈或已改配置。

### 2. 连通性 + IP 冲突
```bash
ping -n 2 -w 2000 192.168.1.1 | tail -3     # 网关
ping -n 2 -w 2000 223.5.5.5 | tail -3       # 外网
arp -a | iconv -f GBK -t UTF-8 | grep "192.168.1.150"
```
ARP 里本机 IP 只出现接口行、无其他 MAC = 无冲突。

### 3. 事件日志找模式（关键一步，区分根因）
```powershell
# 14天内 DHCP/Tcpip 事件分组（50036 等集中在单日 = 路由器 DHCP 故障）
Get-WinEvent -FilterHashtable @{LogName='System'; StartTime=(Get-Date).AddDays(-14)} -ErrorAction SilentlyContinue |
  Where-Object {$_.ProviderName -match 'Dhcp|Tcpip'} | Group-Object Id | Sort-Object Count -Descending
# WLAN 掉线时间线（7021+6062 成对 = 掉线重连；10002 = Intel 扩展模块崩溃）
Get-WinEvent -FilterHashtable @{LogName='System'; StartTime=(Get-Date).AddDays(-14)} -ErrorAction SilentlyContinue |
  Where-Object {$_.Id -in 7021,6062,10002} | Select-Object TimeCreated, Id | Format-List
```
判读（事件 ID 对照表见 references/wifi-event-ids.md）：
- **掉线事件周期性（每 1~3 天一次）** → 网卡省电 bug（Intel AC 9462 高发）
- **DHCP 失败集中在单日** → 路由器/光猫重启或 DHCP 服务故障
- 消息体只有 "Wi-Fi Driver Info" 无细节 → 判读靠时间线 + ID，不靠消息文本

### 4. Intel 无线网卡省电检查（周期性掉线的头号元凶）
```powershell
Get-NetAdapter -Name 'WLAN' | Select-Object DriverVersion, DriverDate   # 驱动版本
Get-NetAdapterAdvancedProperty -Name 'WLAN' | Select-Object DisplayName, DisplayValue, RegistryKeyword
```
注册表 Class 键（网卡实例，需先确认 000x 序号）：
`HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e972-e325-11ce-bfc1-08002be10318}\0003`
- `PnPCapabilities` 没有 0x100 位（如 =16 即 0x10）→ "允许计算机关闭此设备以节约电源" 勾选中 → 掉线元凶
- `MIMOPowerSaveMode` = "0"（REG_SZ）→ 自动 SMPS，2.4G 下切换易掉线
- `EnableSelectiveSuspend` 未设 → 选择性挂起默认开

## 修复：Intel 无线网卡省电（三件套 + 重启网卡）

模板脚本：templates/FixWiFiPower.ps1 + templates/FixWiFiPower.bat（改完 Restart-NetAdapter 才生效，WiFi 断 5~10 秒自愈）：
1. `PnPCapabilities` 16 → 272（0x110，加 0x100 位禁用省电关闭）
2. `EnableSelectiveSuspend` = "0"（REG_SZ）
3. MIMO 节能模式 → 无 SMPS（`Set-NetAdapterAdvancedProperty -RegistryKeyword 'MIMOPowerSaveMode' -RegistryValue 2`）

改完观察一周：不再周期性掉线 = 省电的锅，解决。

## Pitfalls

- **GBK 编码**：`ipconfig`/`ping`/`reg`/`arp` 输出是 GBK，管道进 grep 会报 "Binary file matches" → 必须 `| iconv -f GBK -t UTF-8`。`netsh` 输出有时已是 UTF-8 可直接读。
- **普通用户权限墙（重要）**：terminal 工具以登录用户运行（非管理员）时，写 `HKLM\...\Control\Class\{4d36e972...}` 被拒 —— `reg.exe add`、`Set-ItemProperty`、`Set-NetAdapterAdvancedProperty`、`schtasks /run /ru SYSTEM` 全部"拒绝访问"。不要在这上面耗时间。正确姿势：`write_file` 生成 `.bat`（Start-Process -Verb RunAs 弹 UAC）+ `.ps1` 到桌面，让用户双击、点"是"。
- **MIMOPowerSaveMode 是 REG_SZ 不是 DWORD**（值显示为 `{0}` 或 `REG_SZ 0`），用 Set-NetAdapterAdvancedProperty 写，别用 reg add 猜类型。
- **.ps1 / .bat 里不要写中文**：write_file 的 UTF-8 编码会被 PowerShell 解析成乱码报错。脚本全 ASCII，说明文字放聊天回复里。
- **git-bash 内联 PowerShell 会被 bash 抢先解释**：`$_` 被当 shell 变量、`$(...)` 被当命令替换 —— `powershell -Command "... $(if($e){...}) ..."` 直接 bash syntax error near `{`。任何带 `$` / `{}` / `;` 的 PowerShell 逻辑都写成 `.ps1` 文件再 `-File` 执行；交付前用 `[System.Management.Automation.Language.Parser]::ParseFile($f,[ref]$null,[ref]$errs)` 静态校验语法（写成 check.ps1 跑，别内联）。
- **静态 IP 与 DHCP 池冲突**：能登进光猫/路由器时，把静态 IP 移出 DHCP 池范围；**登不进去（缺超密/管理员密码）时改不了池**，就选高位地址（`.150` / `.200`，池子通常从低位往上发），并在回复里说明冲突可能 + 给改高位重试的兜底，别声称已经"绑定了 MAC"。
- **每套改 IP 的脚本都要配一条还原脚本**（`Set-NetIPInterface -Dhcp Enabled` + `Remove-NetIPAddress` + `Remove-NetRoute` + `Set-DnsClientServerAddress -ResetServerAddresses`），用户改错了一键回退；两个 `.bat` 用 `1-` / `2-` 前缀放桌面。

## 路由器侧（网卡修复后仍掉线才动）

- 移动光猫管理页 `http://192.168.1.1`，HTML 含 `DTS2017...` 注释 + `init_login()` = 华为系光猫；账号密码印在机身标签
- 要真正登进光猫/路由器后台（找密码、超密、改 WiFi/桥接/看 DHCP 池）→ 用技能 `home-router-ont-admin`：先探未授权接口读账号名+锁定状态，再试一次默认密码，**别反复猜密码（三次错锁一分钟）**
- 先看 `ipconfig /all` 的「DHCP 服务器」确定是谁在发 IP（`192.168.1.1` = 直连光猫，`192.168.0.1` = TP-Link 接手），再决定在哪台设备上改池子和绑定；`tplogin.cn` 解析到 TP-Link 公网引导站、永远 200，**不能**用来判断本地路由器在不在线
- DHCP 设置：地址池避开静态 IP；IP-MAC 绑定本机 MAC → 固定 IP
- 2.4G 信道拥堵可固定信道或切 5G（SSID 通常带 -5G 后缀）

## 支持文件

- `references/wifi-event-ids.md` — WLAN/DHCP 事件 ID 语义对照表
- `templates/FixWiFiPower.ps1` + `templates/FixWiFiPower.bat` — Intel 网卡省电修复提权脚本模板
