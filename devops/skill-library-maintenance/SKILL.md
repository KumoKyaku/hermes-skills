---
name: skill-library-maintenance
description: Use when 维护自建技能库：新建、同步、推送前脱敏凭据。
priority: 70
license: MIT
metadata:
  author: 阿库娅 💧
  version: "1.0.0"
  hermes:
    tags: [skills, git, security, secrets, hermes-config, codex]
---

# 技能库维护

维护云却的个人技能库：技能放哪、哪些能动、怎么写、怎么同步到 GitHub、怎么保证凭据不外泄。

## 存储布局（单一真身 + 多 Agent 共享）

```
~/.agents/skills/<分类>/<技能名>/SKILL.md     ← 真身
$HERMES_HOME/skills/                          ← Hermes 自带技能，别动
```

两行配置都要设，缺一个就会两个目录越走越散：

```bash
hermes config set skills.external_dirs '["~/.agents/skills"]'   # 读
hermes config set skills.create_dir '~/.agents/skills'          # 写（新建技能的落点）
```

Codex 用户级原生读 `~/.agents/skills`（`~/.codex/skills` 已废弃）。同名冲突**本地优先**。
改完配置必须重启 gateway 才对 QQ/飞书生效；当前会话系统提示已固定，新会话才看到。

验证：

```python
from agent.skill_utils import get_external_skills_dirs, get_skill_create_dir
print(get_external_skills_dirs(), get_skill_create_dir())
```

> 成本提醒：技能一旦落在 `external_dirs`，后续无用户在场的自动维护会被拒（外部目录对自动筛选只读）。
> 要改这些技能，让用户在前台会话里改，或先 `hermes curator adopt <name>`。

## 哪些技能能动

| 证据 | 含义 |
|---|---|
| `hermes skills list` 的 Source = `builtin` / `official` | 自带，只读 |
| `$HERMES_HOME/skills/.bundled_manifest`（`name:md5` 行）里有名字 | 自带 |
| 名字出现在 `hermes-agent/skills` 或 `optional-skills` | 官方，只读 |
| frontmatter `author: 阿库娅 💧`，或带本机路径/中文场景痕迹 | 自建，可改 |

只靠 manifest 不够：自带技能数常多于清单记录，必须再和官方仓库技能名集合比对，差集才是自建的。
移动时保持 `<分类>/<技能名>/` 结构，Hermes 与 Codex 都递归扫描。

## 新建/修改技能：设计规范速查

规范源文件 `W:\Prompt\rules\Skill设计规范.md`（写之前读一遍）。

- frontmatter 必含 `name` / `description` / `priority` / `license` / `metadata{author, version}`；
  description ≤ 60 字符，触发词放最前
- SemVer：AI 只能递增修订号或次版本号，**主版本必须用户确认**；版本号同时写进 README.md
- 附 `README.md`（教程+版本号）、`DESIGN.md`（取舍）、`CHANGELOG.md`
- 单一职责；`SKILL.md` < 1000 行，深度内容进 `references/`
- **严禁硬编码路径与凭据**：凭据放 `%APPDATA%\SkillConfig\<技能名>\config.yaml`
  （Windows）/ `$XDG_CONFIG_HOME/SkillConfig/<技能名>/`（类 Unix），支持 `<SKILLNAME>_CONFIG_DIR` 覆盖，
  技能里只放 `config.yaml.example`
- 脚本放 `scripts/`，优先复用成熟库；注释写意图与坑，不写版本历史
- Python 脚本先设 `sys.pycache_prefix`（默认 `%TEMP%/SkillPyCache`）避免在技能目录生成 `__pycache__`；
  **不要**用 `sys.dont_write_bytecode = True`（等于每次重编译）
- 产物写到工作区/临时目录，不落技能目录；引用其它技能只写名字

## 同步到 GitHub 镜像

```bash
cd ~/hermes-skills
git pull --rebase
cp -a ~/.agents/skills/. .        # 保持分类结构
git add -A
git status --short                # 确认增/删符合预期
git commit -m "skill(<name>): <一句话>"
git push origin main
```

改完就推，不用问用户。复制前确认技能目录里没有运行态文件（`cp -a` 会一起带走）。
`.gitignore` 需覆盖：`cookies.txt`、`.env`、`*.log`、`__pycache__/`、`*.bak*`、
机场生成的 `clash*.yaml` / `sub_meta.json` / `recommend.txt`。

## 推送前的密钥闸门（硬性）

**仓库是公开的**，提交前必须扫描，命中就停下脱敏，不等“先推再说”。

```bash
# 宽口径键值形态（appSecret / app_secret / api_key / token 后跟长串）
grep -rn -E "(?i)(app_?secret|api_?key|access_?token|client_?secret)\s*[:=]\s*['\"]?[A-Za-z0-9_./+-]{16,}" . --exclude-dir=.git
# 已知服务前缀
grep -rn -E "sk-or-v1-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{30,}|AKIA[0-9A-Z]{16}" . --exclude-dir=.git
# 最可靠：把自己手上的确切凭据字符串逐个 grep
grep -rn -e "<已知密码>" -e "<已知token>" -e "<已知邮箱>" . --exclude-dir=.git
```

闸门适用于：技能正文、references、示例配置、示例脚本、commit message。

### 已经被 GitHub 拦下（`GH013: Push cannot contain secrets`）

1. 改工作区：真值换占位符（`<YOUR_FEISHU_APP_SECRET>` / `<REDACTED>`）
2. 同 commit 未推 → `git commit --amend --no-edit`
3. 已推过 → 重写历史：

```bash
S=<泄露的字符串>
git log --oneline -S "$S" --all        # 先看范围
FILTER_BRANCH_SQUELCH_WARNING=1 git filter-branch -f --tree-filter "\
if [ -f a/file.md ]; then sed -i 's/$S/<REDACTED>/g' a/file.md; fi; \
if [ -f old/file.md ]; then sed -i 's/$S/<REDACTED>/g' old/file.md; fi; \
true" -- --all

git for-each-ref refs/original --format='%(refname)' | xargs -r -n1 git update-ref -d
git reflog expire --expire=now --all && git gc --prune=now
git push --force origin main           # 自改历史后 --force-with-lease 报 stale info
```

4. 验证（返回空才算干净）：`git log --oneline -S "$S" --all`
5. **告诉用户轮换凭据**——历史清了不等于没泄露，公开期间的克隆/fork/缓存可能已留存

## 坑

- 只扫 `FEISHU_APP_SECRET=` 这类写法会漏 `appSecret: xxx`；用宽口径，并且额外把确切字符串 grep 一遍
- `--tree-filter` 以 `[ -f x ] && sed` 结尾、文件不存在时返回非零，整次重写报 `tree filter failed`；末尾补 `true`
- 不清 `refs/original` + reflog，`git log -S` 还能从备份 ref 里搜到旧内容
- “已清理”不能当结论；必须给出暴露时长与轮换建议
