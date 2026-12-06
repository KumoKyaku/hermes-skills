# 设计说明

## 为什么合并成一个

原来拆成 `network-proxy`（起停代理）和 `v2free-proxy`（维护订阅）两个技能，理由是"单一职责"。
实际用起来，这两件事**在任务层面从来不分家**：节点挂了要换订阅，换完必须重启进程验证，
重启完还得配系统代理让浏览器跟上。拆开的代价是每次都要加载两份重叠的上下文，
而且两边都写了"mihomo 路径用原生格式""系统代理对 git 无效"这类重复的坑。

合并后的单一职责定义为：**让这台机器能稳定访问境外网络**。
再往下拆的维度（数据/进程/路由）是内部实现细节，用 `references/` 分层，而不是用技能分层。

`unity-hub-download-fix` 一并并入：它讲的"CDN 按出口 IP 做 GEO 路由 + 用规则强制指定节点"
本质是分流规则的应用案例，属于同一个知识域，`references/unity-download-china.md` 里已有对应内容。

## 分层

```
SKILL.md            ≤230 行，只留：何时用 / 快速开始 / 场景决策表 / 六个硬事实 / 故障速查
                   不写完整步骤，全指向 references
references/
  mihomo-ops.md     进程与工具层：起停、校验、各工具挂代理、坑清单
  flow-rules.md     路由层：组结构、规则写法、流量账
  v2free-api.md     数据源层：面板接口、字段、Cookie
  site-compatibility.md / unity-download-china.md   场景案例
scripts/           全部可执行逻辑，禁止把长命令塞进 SKILL.md
```

判断标准：**会变的东西进 references**（面板接口、站点可达性、具体节点名），
**不变的原则留 SKILL.md**（系统代理不覆盖 git、常驻不耗流量、分流组不能指境外节点）。

## 关键取舍

**凭据强制外置。** `config.yaml` 在 `%APPDATA%\SkillConfig\v2free-proxy\`（沿用旧名字，
避免已配置的机器失效），技能目录只有模板。同一份技能可以分发，各自填自己的账号。
这个仓库是 public 的，任何硬编码凭据都会立刻泄露——`.gitignore` 里已排除
`cookies.txt`、`.env`、`clash*.yaml`、`sub_meta.json`。

**脚本用标准库。** urllib + http.cookiejar，唯一外部依赖是 PyYAML（Hermes venv 自带）。
好处是 Hermes / 系统 Python / Codex 三方环境都能直接跑，不用先 pip install。

**重排而不裁剪。** `probe --apply` 默认只调顺序，因为 `proxy-groups` 按名字引用节点，
删掉被引用的节点会让整份配置加载失败。裁剪必须显式 `--keep-top`，且会同步清理组内引用。

**自启用启动文件夹而非计划任务。** 实测 Task Scheduler 上下文网络受限
（gateway 从 schtasks 启动时 QQ Bot 取 token 失败），启动文件夹在用户会话内运行，网络正常。
VBS 必须存成 UTF-16 LE + BOM，否则含中文的路径（`OneDrive\翻墙`）在 WSH 里变乱码。

**系统代理只写 HKCU。** 不需要管理员，不碰 HKLM，改完调 `InternetSetOption` 通知系统即时生效。
自带内网 bypass（`localhost;127.*;10.*;172.16-31.*;192.168.*;<local>`），
否则访问路由器后台和局域网共享会绕远路。

## 已知限制

- 面板是自建改版的 SSPanel，接口无文档，字段名从页面 JS 逆出。面板升级后可能失效，
  排查时对照 `references/v2free-api.md`。
- 延迟测速依赖 mihomo 的 RESTful API，需要它先跑起来。`update` 会把 `external-controller`
  注入 `clash.yaml` 来打破这个先有鸡还是先有蛋的问题。
- 倍率（`0.5倍率` / `0.8倍率`）只体现在节点名里，脚本不参与加权排序。要按倍率优化就改
  `filter_names`，别动测速逻辑。
- `unity-download-china.md` 里的规则示例含具体节点名（如 `🇹🇼 台湾4h`），
  换订阅后节点名会变，注入规则前要先确认该节点仍在配置里。

## 目录约定

| 路径 | 内容 | 进 git |
|---|---|---|
| 技能目录 | SKILL.md / references / scripts / 模板 | 是 |
| `%APPDATA%\SkillConfig\v2free-proxy\` | config.yaml、cookies.txt | **否** |
| `%USERPROFILE%\OneDrive\翻墙\v2free\` | 生成的配置与报告 | **否** |
| 启动文件夹 | `mihomo-autostart.vbs` | **否** |
