# 设计说明

## 职责边界

这个技能只负责**数据与配置**：登录面板、下载订阅、筛选节点、生成 mihomo 能吃的 yaml、升级二进制。

「怎么把流量导进代理」不属于它——那是 `network-proxy` 的事（起停进程、curl/git/pip 挂代理、系统代理）。
两者通过文件契约解耦：`v2free-proxy` 写 `clash.yaml`，`network-proxy` 读它启动 mihomo。

这样拆的理由：订阅维护是低频、有状态（凭据、cookie、token）的动作；起停代理是高频、无状态的动动作。
混在一个技能里会让「只想开代理」的场景被迫加载一堆机场知识。

## 数据流

```
config.yaml（凭据）
      │
      ▼
登录 /auth/login ──► Cookie（持久化到配置目录）
      │
      ▼
用户中心 /user ──► 提取 /link/<token> + 流量到期信息
      │
      ▼
/link/<token>?clash=2 ──► 订阅 yaml（298 节点）
      │
      ├──► clash_raw.yaml      原文，用于 diff 面板是否改格式
      └──► clash.yaml          注入 external-controller，给 mihomo 用
                │
                ▼
        mihomo（network-proxy 负责启动）
                │
                ▼
        /proxies/<name>/delay ──► 延迟表 ──► recommend.txt
                │
                ▼
        probe --apply ──► 重排 clash.yaml
```

## 关键取舍

**会话持久化而不是每次登录。**
面板对频繁登录有风控。Cookie 存到配置目录的 `cookies.txt`（`MozillaCookieJar` 格式），
下次先探 `/user` 判断会话是否还有效，有效就直接复用。代价是 cookie 可能过期，
所以 `fetch_user_page` 发现页面里没有 `/link/` 会自动重登一次。

**重排而不是裁剪。**
`probe --apply` 只调整 `proxies` 的排列顺序和各组内的成员顺序，默认不删除任何节点。
原因：mihomo 的 `proxy-groups` 用**名字**引用节点，删掉一个仍被引用的节点会让整个配置加载失败。
`--keep-top N` 是显式选择的裁剪，风险由使用者承担（文件先备份）。

**注入 `external-controller` 而不是要求手工加。**
订阅原文没有管理接口，没有它就没法批量测延迟。注入只发生在 `clash.yaml`，
`clash_raw.yaml` 永远是面板给的原文，方便确认「是面板变了还是我改坏了」。

**用标准库 urllib，不用 requests。**
脚本要在 Hermes 的 venv、系统 Python、Codex 环境里都能跑。urllib + http.cookiejar 够用，
还能省掉「这个环境没装 requests」的扯皮。唯一外部依赖是 PyYAML，Hermes venv 自带；
缺了会给出明确的错误而不是 traceback。

**凭据与技能强制分离。**
规范要求技能内不能硬编码账号密码。凭据放 `%APPDATA%\SkillConfig\v2free-proxy\config.yaml`，
技能目录里只有 `config.yaml.example` 模板。同一份技能可以分发给别人，各自填自己的账号。

## 已知限制

- 面板是自建改版的 SSPanel 风格，接口没有文档。字段名、路径都是从页面 JS 里逆出来的，
  面板升级后可能失效。`references/panel-api.md` 记录了当前的接口细节，失效时按那份对照排查。
- 延迟测速走 mihomo 的 RESTful API，需要 mihomo 先起来。这是一个先有鸡还是先有蛋的问题，
  所以 `update` 会把 `external-controller` 写进 `clash.yaml`，保证用它启动的实例一定能测。
- 节点倍率（`0.5倍率`、`0.8倍率`）只体现在名字里，脚本不解析倍率做加权排序。
  需要按倍率优化时，改 `filter_names` 或加排序权重，不要改测速逻辑。

## 目录约定

| 路径 | 内容 | 进 git 吗 |
|---|---|---|
| 技能目录 | SKILL.md / 脚本 / 文档 / 模板 | 是 |
| `%APPDATA%\SkillConfig\v2free-proxy\` | config.yaml、cookies.txt | **否** |
| `%USERPROFILE%\OneDrive\翻墙\v2free\` | 生成的配置与报告 | **否** |
