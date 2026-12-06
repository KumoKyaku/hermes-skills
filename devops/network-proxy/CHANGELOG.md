# 变更记录

## 2.0.0

合并重构：`network-proxy` + `v2free-proxy` + `unity-hub-download-fix` 三合一。

- 单一入口 SKILL.md，按场景给决策表，长内容全部下沉到 references/
- 脚本集中：`v2free_update.py` / `update_mihomo.py` / `install_autostart.py` / `toggle_system_proxy.py`
- 新增 `references/mihomo-ops.md`（起停/验证/各工具挂代理/坑清单）
- 新增 `references/flow-rules.md`（策略组结构、规则改法、流量账、烧流量错配告警）
- `references/panel-api.md` → `references/v2free-api.md`
- Unity 内容合并进 `references/unity-download-china.md`，取消独立技能

旧 `network-proxy`（1.0.0）没有独立的 CHANGELOG，其内容已并入 `mihomo-ops.md`
与 `unity-download-china.md`；以下为原 `v2free-proxy` 的版本记录。

## 1.2.0

新增
- `scripts/toggle_system_proxy.py`：Windows 系统代理开关（`--on` / `--off` / `--status`）。
  只写 HKCU 的 Internet Settings，带内网 bypass，调 `InternetSetOption` 让改动即时生效。
  非管理员权限即可运行

验证
- 对照实验确认接管有效：关闭系统代理时 PowerShell 访问 google 抛 WebException，
  开启后返回 204；同时国内站点仍为 `🧱国内网络[DIRECT]`，不消耗套餐

## 1.1.0

新增
- `scripts/install_autostart.py`：开机自启开关（`--on` / `--off` / `--status`），
  写 Windows 启动文件夹的 VBS，隐藏窗口启动，不动计划任务

修复
- **`probe --apply` 会把分流组改坏**：原实现对所有组统一重排首选成员，
  导致「🧱国内网络」组首选从 `🎯不用代理` 变成境外节点，`GEOIP,CN` 的国内流量
  全部走代理（实测日志：`aka.ms:443 match GeoSite(CN) using 🧱国内网络[🇭🇰 香港6-VIP88]`）。
  现在只交换节点成员的位置，`DIRECT` / `REJECT` / 其它组名原位不动
- `--keep-top` 裁剪后未清理组内引用，会留下指向已删节点的成员导致 mihomo 拒绝加载
- VBS 生成的引号转义错误（`sh.Run ""C:\..."` 语法错误），且必须写成 UTF-16 LE + BOM，
  否则含中文的路径（`OneDrive\翻墙`）在 WSH 里变乱码

## 1.0.0

首个可用版本，基于 2026-12-06 的实测。

新增
- `scripts/v2free_update.py`：`show` / `update` / `probe` / `probe --apply` 四个子命令
- `scripts/update_mihomo.py`：从 GitHub 官方 release 升级 mihomo，支持 `--check`、`--proxy`、`--zip`（离线安装）
- `config.yaml.example`：凭据与输出路径模板，支持 `V2FREE_PROXY_CONFIG_DIR` 覆盖
- `references/panel-api.md`：面板接口、字段大小写、Cookie 行为的实测记录

实测数据（供对照，会随时间变化）
- 面板 `w1.xmoney.top`，账号 VIP2、剩 43.07GB、到期 2028-11-30
- 订阅 `clash=2` 共 298 个节点：vless 167 / hysteria2 43 / anytls 81 / vmess 7
- 延迟测速 141/293 存活，最快香港 18ms
- mihomo 从 v1.19.21 升级到 v1.19.34 后，同一份配置正常加载

踩过的坑（已修）
- 登录字段大小写：`Email`/`Password` 会被面板静默忽略并回「邮箱不存在」，必须用小写 `email`/`passwd`
- 登录成功后回 302，跟随重定向会把 HTML 当 JSON 解析 → 单独用 no-redirect opener
- GitHub release 的 zip 里文件名带版本号（`mihomo-windows-amd64-v1.19.34.exe`），
  精确匹配 `mihomo.exe` 会失败；且按子串匹配会把 compatible 版误当标准版
- mihomo 运行时二进制被占用，Windows 覆盖会 PermissionError → 下载与安装分两步，失败时留存 zip
