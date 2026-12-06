---
name: skill-authoring-standards
description: Use when 创建或修改 Skill：按云却的规范写 frontmatter 与骨架。
priority: 95
license: MIT
metadata:
  author: 阿库娅 💧
  version: "1.0.0"
  hermes:
    tags: [skill, authoring, conventions, frontmatter, packaging, codex]
related_skills: [hermes-agent-skill-authoring]
---

# Skill Authoring Standards

云却对 Skill 的统一设计规范。**任何新建/修改 Skill 的动作都先按这里来**，不要凭感觉写。
权威原文：`W:\Prompt\rules\Skill设计规范.md`（`alwaysApply: true`）—— 规范与本文冲突时以原文为准，并回来修正本文。

`hermes-agent-skill-authoring` 讲的是 Hermes 仓库内置 SKILL.md 的写法；本文讲的是**交付给用户个人技能库**的那一套（Codex/CodeMaker 也读），两者不冲突但要同时满足。

## 何时使用

- 新建一个 Skill
- 迭代、重构、拆分或合并现有 Skill
- 用户说"按规范改""这个技能不合格"

## 一、职责边界

- **单一职责**：一个 Skill 只干一件事，复杂任务用多个 Skill 串联，不写"万能技能"。
- **项目专用加后缀**：项目专用技能名后必须带项目后缀，避免多个项目里同名功能打架。
- **把每个 Skill 当 Application 看待**：有版本、有文档、有变更记录、有可执行入口。

## 二、文件与目录骨架

```
<skill-name>/
  SKILL.md            # 文件名必须大写，技能注册系统靠它识别
  README.md           # 使用教程，版本号放这里
  DESIGN.md           # 设计文档：取舍与边界
  CHANGELOG.md        # 变更记录
  Tasks.md / TODO.md  # 技能大或需要迭代时才要
  config.yaml.example # 配置模板（凭据永远不写在技能里）
  scripts/            # 可重复执行的脚本
  references/         # 按需加载的深度资料
  templates/          # 供复制的骨架文件
```

- **SKILL.md 保持精简**（< 1000 行）。大量静态资料、长文档进 `references/`，按需加载。
- **列表、黑白名单、阈值必须是配置文件**，不在 SKILL.md 里写死。
- **引用另一个 Skill 只写名字**，绝不写绝对路径 —— 对方装在哪无法预知。

## 三、frontmatter 契约

```yaml
name:
description:
priority:            # 数值越大越优先；功能冲突时高优先级胜出，低优先级 fallback
license:
metadata:
  author:
  version: "0.0.1"
```

- `description` 是**触发条件**（"Use when …"），不是功能摘要。首句写完，短到能进索引。
- `version` 走 SemVer：
  - 修订号 = 向下兼容的修正（**默认升级项**）
  - 次版本号 = 向下兼容的新增功能
  - **主版本号 AI 禁止擅自升**，必须用户确认
- 技能带 CLI 或 `--version` 时，版本号必须与 frontmatter 一致。

## 四、配置与凭据

- 配置目录按 XDG 规范，优先读环境变量 `<SKILLNAME>_CONFIG_DIR`：
  - Windows：`%APPDATA%\SkillConfig\<SkillName>\`
  - Linux/macOS：`$XDG_CONFIG_HOME/SkillConfig/<SkillName>/`（无则 `~/.config/...`）
- **严禁在技能与脚本里硬编码账号、密码、token**。凭据只进外部配置文件，并**必须配一份模板**引导用户填。
- **严禁硬编码绝对路径**（尤其带用户名的）。用相对路径、环境变量、系统目录推导（`os.path.expanduser("~")`、`%APPDATA%`），并给「留空则自动探测」的兜底。

## 五、脚本优先

- 复杂操作（转换、校验、抓取、安装）**写成 `scripts/` 里的脚本**，让模型调用，而不是每次临时现写 —— 临时脚本稳定性差、无法复用。
- **优先用评分高的现成库**，第三方库搞不定才自己写。
- 脚本要能被真实执行验证：写完必须实际跑一遍（含错误路径），不要只做静态检查。
- 输出产物写到工作区或系统临时目录，**技能目录保持干净**。

## 六、代码风格

- **中文注释**。
- 注释写功能说明、设计意图、坑点；**不写版本号、不写修改历史**（配置/协议格式版本、引用工具的元信息除外）。
- Python 脚本禁止在技能目录生成 `__pycache__`：导入本地模块**之前**设
  `sys.pycache_prefix`（默认 `<系统临时目录>/SkillPyCache`，可用 `SKILL_PYCACHE_PREFIX` 覆盖）。
  **不要用 `sys.dont_write_bytecode = True`** —— 那等于每次重编译，重型技能反而慢一个数量级。

## 七、流程与阶段

- 关键业务技能用 **Plan-Validate-Execute**：先出计划 → 用户确认或脚本校验 → 再执行。
- **流程编排与阶段定义严格分开**：编排只引用阶段的语义名，阶段定义本身不带序号。阶段名才是最稳的锚点，加序号后增删必然乱序并诱发幻觉。

## 八、学习能力

- Skill 可内置「会话复盘 + 重点学习用户纠正」的能力，但**只能写在 SKILL.md 正文与 `references/`**，且**只由用户显式触发**。
- 禁止把学习相关关键词写进 frontmatter 的 `description`/`tags` —— 泛化关键词会命中所有技能。

## 常见坑

| 坑 | 后果 | 做法 |
|---|---|---|
| 只写 SKILL.md，没 README/DESIGN/CHANGELOG | 不符合规范，用户会打回 | 四个文件一次建齐 |
| 把账号密码写进 SKILL.md 或脚本 | 泄漏 + 违反规范 | 进 `%APPDATA%\SkillConfig\<name>\config.yaml`，技能里只留 `.example` 模板 |
| 把绝对路径写进脚本 | 换机器/换用户直接崩 | 环境变量 + `expanduser` + 自动探测 |
| 脚本写完不跑 | 交付即坏（语法过、逻辑错） | 真实执行一遍，含失败分支 |
| 输出文件落在技能目录 | 技能目录被产物污染 | 输出到工作区或临时目录 |
| description 写成功能摘要 | 该触发时不触发 | 写成 "Use when <场景>" 的触发句 |

## 交付前自检

- [ ] SKILL.md < 1000 行，深度内容在 `references/`
- [ ] frontmatter 六字段齐全（name/description/priority/license/metadata.author/metadata.version）
- [ ] 无硬编码路径、无硬编码凭据，配置有 `.example` 模板
- [ ] `scripts/` 里的脚本都真跑通过
- [ ] README/DESIGN/CHANGELOG 存在，版本号一致
- [ ] 技能目录里没有产物、没有 `__pycache__`
