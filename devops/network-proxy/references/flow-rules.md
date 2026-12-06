# 分流规则与流量计算

## 组结构

V2free 订阅自带的 5 个策略组，`mode: rule`：

| 组 | 类型 | 默认 | 作用 |
|---|---|---|---|
| `🧱国内网络` | select | `🎯不用代理` → DIRECT | 国内流量直连，**不计套餐** |
| `🔰节点选择` | select | `♻️自动选择` | 未匹配流量的最终出口 |
| `♻️自动选择` | url-test | 自动 | 按 `url` 延迟挑节点，`interval: 86400` |
| `🎯不用代理` | select | DIRECT | 直连 |
| `🛑屏蔽拦截` | select | REJECT | 广告/追踪 |

## 规则结构（817 条，从上往下第一条命中即决定）

| 类型 | 条数 | 说明 |
|---|---|---|
| `DOMAIN-SUFFIX` | 500 | 域名后缀匹配，主力 |
| `IP-CIDR` / `IP-CIDR6` | 257 / 21 | 网段 |
| `PROCESS-NAME` | 11 | 按进程分流（某程序强制直连/代理） |
| `GEOSITE` | 8 | 内置域名集合（google / telegram / cn 等） |
| `DOMAIN` / `DOMAIN-KEYWORD` | 10 / 5 | 精确域名、关键词 |
| `GEOIP` | 3 | 按 IP 归属地 |
| `MATCH` | 1 | 兜底 |

最后两条决定"没匹配上的流量"去哪：

```yaml
GEOIP,CN,🧱国内网络,no-resolve     # 国内 IP → 直连
MATCH,🔰节点选择                   # 其余 → 代理
```

## 改规则

编辑 `clash.yaml` 的 `rules:` 段，插在 `GEOIP,CN` 与 `MATCH` **之前**（越靠前优先级越高），
然后重启 mihomo。例：让某域名强制走台湾节点

```yaml
- DOMAIN-SUFFIX,unity3d.com,🇹🇼 台湾4h
```

改完看日志确认命中：

```
[TCP] ... --> download.unity3d.com:443 match DomainSuffix using 🔰节点选择[🇹🇼 台湾4h]
```

## 流量账

| 项 | 消耗 |
|---|---|
| mihomo 常驻、无人使用 | **0**（只是监听本地端口） |
| 国内站点（百度/B站/微信/银行） | **0**，命中 `GEOSITE,CN` / `GEOIP,CN` → DIRECT |
| 境外站点 | 按节点倍率计费（0.5～1.0 倍） |
| `♻️自动选择` 的 url-test | `interval: 86400`，162 节点各探测一次 ≈ 1 MB/天 |
| BT 节点 | 单独计费口径，默认已被 `exclude_keywords` 过滤 |

结论：**开着不费流量，用才费流量。** 想省钱就控制境外流量，而不是关代理。

## ⚠️ 最容易烧光套餐的错配

把 `🧱国内网络` 组的首选从 `🎯不用代理` 换成境外节点。后果：`GEOIP,CN` 命中的
**全部国内流量**都送进节点计费，几十 GB 几小时见底。日志里能直接看出来：

```
--> aka.ms:443 match GeoSite(CN) using 🧱国内网络[🇭🇰 香港6-VIP88-0.8倍率]   ← 错
--> www.baidu.com:443 match GeoSite(CN) using 🧱国内网络[DIRECT]            ← 对
```

`scripts/v2free_update.py probe --apply` 已加保护：只交换**节点成员**的位置，
`DIRECT` / `REJECT` / 其它组名保持原位。改完务必复查这两个组的首个成员：

```python
import yaml
doc = yaml.safe_load(open("clash.yaml", encoding="utf-8"))
for g in doc["proxy-groups"]:
    if g["name"] in ("🧱国内网络", "🎯不用代理"):
        print(g["name"], "->", g["proxies"][0])
```

期望输出 `🧱国内网络 -> 🎯不用代理`、`🎯不用代理 -> DIRECT`。

## 两种流量入口的区别

| 入口 | 影响范围 | 关掉后 |
|---|---|---|
| 系统代理（`toggle_system_proxy.py`） | 浏览器、Office、大部分 GUI 应用 | 这些程序直接连不上境外站点 |
| mihomo 进程本身 | 提供 127.0.0.1:7890 端口 | 所有代理请求失败（含系统代理） |

两者独立：关系统代理后 mihomo 仍在跑但零流量；关 mihomo 则系统代理也会连不上。
只想省心又省流量，就保持 mihomo 常驻 + 系统代理按需开关。
