# Windows WiFi / DHCP 事件 ID 对照表

来源：本机 (Intel AC 9462 / Windows 10) 实测 + 微软事件日志语义。判读时靠 **ID + 时间线**，不靠消息文本（很多消息体只有 "Wi-Fi Driver Info"）。

## WLAN-AutoConfig / Netwtw（Intel 无线驱动）

| 事件 ID | Provider | 含义 |
|---------|----------|------|
| 7021 | WLAN-AutoConfig | 无线连接状态变化（漫游/掉线/重连触发点） |
| 6062 | Netwtw (Intel) | Wi-Fi Driver Info，与 7021 成对出现 = 一次掉线重连周期 |
| 10001 / 10002 | WLAN 扩展 | "WLAN 扩展模块已启动/停止"，路径 `IntelIHVRouter08.dll` — Intel 驱动组件重启，掉线时常见 |
| 8001 / 8003 | WLAN-AutoConfig | 连接失败/断连原因 |

**判读模式**：`7021+6062` 成对出现且周期性（每 1~3 天一次）→ 网卡省电/驱动 bug 导致的间歇掉线。若伴随 `10002`（扩展模块停止）→ 驱动组件崩溃重启，掉线更严重。

## Microsoft-Windows-Dhcp-Client

| 事件 ID | 含义 |
|---------|------|
| 50036 | DHCP 获取/续租失败（拿不到地址） |
| 50037 | DHCP 租约相关错误 |
| 50103 / 50104 / 50105 / 50106 | DHCP 租约获取/释放过程事件 |
| 51046 / 51047 | DHCPv6 对应事件 |

**判读模式**：50036 等集中出现在**单日单时段**（如 13:32~13:41 一串）→ 路由器/光猫重启或 DHCP 服务故障。DHCP 失败期间客户端拿 APIPA (169.254.x.x) → 之后租约变化 IP 就"跳"了。

## 其他有用 ID

| 事件 ID | 含义 |
|---------|------|
| 4199 (Tcpip) | IP 地址冲突（静态 IP 被别的设备占用）— 14 天内出现说明冲突是当前问题 |
| 4000 (Netwtw) | Intel 驱动错误 |

## 快速查询命令

```powershell
# 某类事件 14 天分组统计
Get-WinEvent -FilterHashtable @{LogName='System'; StartTime=(Get-Date).AddDays(-14)} -ErrorAction SilentlyContinue |
  Where-Object {$_.ProviderName -match 'Dhcp|Tcpip'} | Group-Object Id | Sort-Object Count -Descending
# 掉线时间线
Get-WinEvent -FilterHashtable @{LogName='System'; StartTime=(Get-Date).AddDays(-14)} -ErrorAction SilentlyContinue |
  Where-Object {$_.Id -in 7021,6062,10002} | Select-Object TimeCreated, Id | Format-List
```
