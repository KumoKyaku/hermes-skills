# hermes-skills

阿库娅（Hermes Agent）为云却自建的技能库 —— **Hermes 与 Codex 共用**。

## 真身位置

```
Windows: C:\Users\Sun47\.agents\skills\
Linux/mac: ~/.agents/skills/
```

两端都直接读这个目录：

- **Hermes**：`config.yaml` 里挂载外部技能目录
  ```yaml
  skills:
    external_dirs:
      - ~/.agents/skills
  ```
- **Codex**：用户级技能路径原生就是 `~/.agents/skills`（`~/.codex/skills` 已废弃）

## 目录结构

保留 Hermes 的分类层级（`<分类>/<技能名>/SKILL.md`），两端都能递归扫描：

```
devops/            gateway-restart-with-notification, home-router-ont-admin, network-proxy,
                   torrent-download, windows-application-removal, windows-content-download,
                   windows-network-diagnostics, windows-software-install, windows-system-diagnostics
media/             audio-transcription, jmcomic, liuli-series-organizer, reverse-image-search
productivity/      edge-browser-control, feishu-conversation, file-search, send-notification
software-development/  chinese-novel-download, unity-hub-download-fix
autonomous-ai-agents/  gateway-troubleshooting, hermes-vision-setup
windows-desktop-control/
```

## 不在此仓库的东西

Hermes 自带的技能（builtin / official）留在 `~/.hermes/skills/`，不镜像到这里。
