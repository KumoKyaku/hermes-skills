# network-proxy

翻墙一体化技能：**V2free 订阅维护 + mihomo 起停与升级 + 系统代理 + 分流规则**。

原 `network-proxy`、`v2free-proxy`、`unity-hub-download-fix` 三个技能合并而成。
**当前版本：2.0.0**

## 覆盖范围

| 能力 | 入口 |
|---|---|
| 拉最新订阅、看账号余量 | `scripts/v2free_update.py update` / `show` |
| 测节点延迟、按最快排序 | `scripts/v2free_update.py probe --apply` |
| 升级 mihomo 二进制 | `scripts/update_mihomo.py` |
| 开机自启 | `scripts/install_autostart.py --on/--off/--status` |
| 浏览器走代理 | `scripts/toggle_system_proxy.py --on/--off/--status` |
| 起停、校验、各工具挂代理 | `references/mihomo-ops.md` |
| 分流规则与流量计算 | `references/flow-rules.md` |
| 面板接口细节 | `references/v2free-api.md` |
| 站点可达性 | `references/site-compatibility.md` |
| Unity 下载被 GEO 重定向 | `references/unity-download-china.md` |

## 安装

```bash
# 凭据放到技能目录之外
mkdir -p "$APPDATA/SkillConfig/v2free-proxy"
cp config.yaml.example "$APPDATA/SkillConfig/v2free-proxy/config.yaml"
# 编辑 config.yaml 填 email / password
```

配置目录可用 `V2FREE_PROXY_CONFIG_DIR` 覆盖。技能本身不要放任何凭据。

## 典型用法

```bash
# 节点大面积超时：换订阅 + 重排
python scripts/v2free_update.py update
python scripts/v2free_update.py probe --apply

# 让它常驻，并让浏览器自动走
python scripts/install_autostart.py --on
python scripts/toggle_system_proxy.py --on

# 订阅里出现新协议（anytls/xhttp）导致启动失败：升级内核
python scripts/update_mihomo.py --check --proxy 127.0.0.1:7890
```

## 三条最容易踩的线

1. **系统代理 ≠ 全局代理**。git / curl / pip 都不读它，各自要单独配（见 `mihomo-ops.md`）。
2. **常驻不耗流量**。只有命中「走节点」规则的连接计费；国内流量走 DIRECT，0 消耗。
3. **别把 `🧱国内网络` 组指向境外节点**，那会把全部国内流量送进套餐。日志里搜
   `using 🧱国内网络[DIRECT]` 就能确认，详见 `flow-rules.md`。

## 相关技能

- `send-notification` — 需要把"代理挂了"之类结论主动推给你时用
- `hermes-deployment` — Hermes 自身组件的部署与排错
