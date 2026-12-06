# OpenClaw Removal — Worked Example

This documents the session where OpenClaw (a Node.js AI agent CLI, predecessor
to Hermes on this machine) was fully discovered, data migrated, and remnants
cleaned up.

## What We Found

### Data Directories
- `C:\Users\Sun47\.openclaw\` — main data dir (config, agents, memory, cron,
  credentials, devices, extensions, sessions, workspace, logs, media)
- `C:\Users\Sun47\.openclaw-dev\` — dev profile config
- `C:\Users\Sun47\OneDrive\OpenClaw_Backup_2026-03-05\` — OneDrive backup
- `C:\Users\Sun47\OneDrive\OpenClaw_PreRestore_20260308-110755\` — backup
- `C:\Users\Sun47\AppData\Local\npm-global\node_modules\openclaw\` — npm module

### Startup Entry
- **Type**: Windows Task Scheduler (schtasks)
- **Task name**: `\OpenClaw Gateway`
- **Action**: `C:\Users\Sun47\.openclaw\gateway.cmd` → launches OpenClaw
  gateway via Node.js
- **Trigger**: At user logon
- **Status**: Disabled (had failed previously)
- **Removal needed**: Admin privileges (`Unregister-ScheduledTask` requires
  elevation)

### Key Config in `openclaw.json`
- **Providers**: OpenRouter, Volcengine (火山引擎), LongCat, Bailian (百炼)
- **Channels**: Feishu (飞书) + OneBot (QQ Bot)
- **Feishu credentials**: `appId: cli_a92c46bbb5b99bb5`,
  `appSecret: <YOUR_FEISHU_APP_SECRET>`
- **OneBot**: WebSocket to 127.0.0.1:3001, token-auth

### Memory Database
- `C:\Users\Sun47\.openclaw\memory\main.sqlite` (69KB SQLite)

## Migration: OpenClaw → Hermes

### Feishu Platform
1. Extract `appId` + `appSecret` from `openclaw.json` → `channels.feishu`
2. Write to Hermes `.env`:
   ```
   FEISHU_APP_ID=cli_a92c46bbb5b99bb5
   FEISHU_APP_SECRET=<YOUR_FEISHU_APP_SECRET>
   ```
3. Enable in Hermes `config.yaml`:
   ```yaml
   platforms:
     feishu:
       enabled: true
   ```

### OneBot (QQ Bot)
Already migrated to Hermes' native QQ Bot platform before this session.

### What Was NOT Worth Keeping
- Provider configs (API keys partially redacted, Hermes has its own provider
  config format)
- Session logs (30+ JSONL, mostly stale from March 2026)
- Agent models list (outdated model IDs)

## Startup Discovery Process

The most instructive part. The typical Windows autostart locations were checked
in this order:

| Location | Result | Tool Used |
|----------|--------|-----------|
| Startup folder | Empty | `ls` |
| Registry HKCU Run | Not found | `reg query` |
| Registry HKLM Run | Not found | `reg query` |
| Services | Not found | `sc query` |
| PowerShell profile | Not found | `cat` |
| **Task Scheduler** | **FOUND** | `Get-ScheduledTask` via PowerShell |

The Task Scheduler entry was missed by simple `schtasks /query` in git-bash
(no output at all — MSYS swallowed it). The working approach was a
PowerShell script:

```powershell
# find_task.ps1
$tasks = Get-ScheduledTask | Where-Object { $_.TaskName -like '*Gateway*' }
foreach ($t in $tasks) {
    Write-Output ("Task: " + $t.TaskName + " State: " + $t.State + " Path: " + $t.TaskPath)
}
```

Run via: `powershell -File "C:\path\to\find_task.ps1"`
