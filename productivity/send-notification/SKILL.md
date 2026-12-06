---
name: send-notification
description: "Send proactive notifications to 云却 via QQ Bot or Feishu using hermes send CLI"
version: 1.3.0
author: 阿库娅 💧
---

# Send Notification to 云却

Send a proactive notification/message to 云却 through available messaging platforms.

## User Info

- Name: 云却
- QQ (QQ号): 479813005
- Timezone: Asia/Shanghai

## Available Delivery Targets

Discovered via `hermes send --list`. Always re-discover at session start:

### Feishu
- **Target string:** `feishu:oc_24926d13d00822cf91659c5f72ab5ed6`
- **Type:** DM (direct message)
- **⚠ open_id is app-scoped** — if the Feishu bot was reconfigured (e.g. migrated from OpenClaw), the user must DM the bot first to establish a current open_id. The `hermes send` tool may still list the old open_id (from gateway state cache), but it will fail for direct API calls with `open_id cross app`.

### QQ Bot
- **Target string:** `qqbot:CA8F4A9F59F6F80DAAF5DE4F674EB2C5`
- **Type:** DM (direct message)

## How to Send

### Basic Usage

```bash
# Send plain text message
hermes send --to feishu:oc_24926d13d00822cf91659c5f72ab5ed6 "your message here"

# Send via QQ Bot
hermes send --to qqbot:CA8F4A9F59F6F80DAAF5DE4F674EB2C5 "your message here"

# Send to both
hermes send --to feishu:oc_24926d13d00822cf91659c5f72ab5ed6 "msg"
hermes send --to qqbot:CA8F4A9F59F6F80DAAF5DE4F674EB2C5 "msg"
```

### Send from a File

```bash
hermes send --to feishu:oc_24926d13d00822cf91659c5f72ab5ed6 --file /path/to/report.txt
```

### Add a Subject Line

```bash
hermes send --to feishu:oc_24926d13d00822cf91659c5f72ab5ed6 --subject "[通知]" "message body"
```

## Cron Job Delivery

When creating a cron job with the `cronjob` tool, use:
- `deliver: "feishu"` — delivers to Feishu home channel
- `deliver: "qqbot"` — delivers to QQ Bot home channel
- `deliver: "feishu:oc_24926d13d00822cf91659c5f72ab5ed6"` — specific Feishu DM
- `deliver: "qqbot:CA8F4A9F59F6F80DAAF5DE4F674EB2C5"` — specific QQ DM
- `deliver: "feishu:oc_...,qqbot:CA8F..."` -- deliver to both platforms
- `deliver: "all"` -- fan out to ALL connected home channels (verified working from gateway context; broadcasts to Feishu, QQ Bot, and every other connected platform simultaneously)

### Cron Job Pattern (Scheduled Weather/Location-Aware Notifications)

For daily scheduled notifications that need location awareness (e.g. weather forecasts):

1. Determine the user's city using IP geolocation (see `references/ip-geolocation-china.md` for reliable services)
2. Set the cron schedule (e.g. `"0 8 * * *"` for daily at 8am)
3. The prompt should be self-contained — the cron job runs in a fresh session with no prior context
4. Use `deliver` to route to the target platform
5. Optionally attach the `send-notification` skill to the cron job for reference

**Example — daily weather:**
```bash
# Done via cronjob tool:
# schedule: "0 8 * * *"
# prompt: "查询广州今日天气预报，以可爱风格汇报给云却..."
# deliver: "qqbot:CA8F4A9F59F6F80DAAF5DE4F674EB2C5"
```

#### Weather Data Fetching Technique

For fetching and processing weather data in a cron job, **use `execute_code`** instead of chained terminal + inline Python. This avoids cross-environment path issues (see `references/weather-data-fetching.md` for full details).

**⚠️ 2026-08-15 教训：固定格式任务（如天气早报）优先用 no_agent 脚本模式，不要用 LLM！**

早上 8 点整点是 DeepSeek API 高峰期，响应可达 400-600+ 秒（8/14 实测 API 等待 409s+291s），而 cron 默认 600 秒无活动超时，导致天气 cron 连续失败（8/13、8/15 均 TimeoutError）。天气报告格式固定，完全不需要 LLM 推理。改法：

```bash
# 1. 写脚本 ~/AppData/Local/hermes/scripts/weather_daily.py（抓 wttr.in + 模板文本 + print 报告）
# 2. cronjob update:
#    no_agent: true
#    script: weather_daily.py
#    skills: []
#    deliver: "qqbot:CA8F4A9F59F6F80DAAF5DE4F674EB2C5"
# 3. 手动 cronjob run 验证（日志 grep 'delivered to qqbot'）
```

no_agent 模式：脚本 stdout 非空即直接投递，零 LLM 依赖、零超时风险、零 token 费用。诊断思路：`grep <job_id> logs/agent.log` 看失败原因（`idle for 601s` = API 高峰期超时，非投递问题）。

```python
from hermes_tools import terminal
import json

result = terminal("curl -s wttr.in/Guangzhou?format=j1")
data = json.loads(result["output"])

today = data["weather"][0]
current = data["current_condition"][0]

# Build your report from:
# - current["temp_C"], current["FeelsLikeC"], current["humidity"]
# - current["weatherDesc"][0]["value"]
# - today["maxtempC"], today["mintempC"]
# - today["hourly"] — 3-hour forecast blocks
# - today["astronomy"][0] — sunrise, sunset, moon
```

**Key pitfalls (documented fully in `references/weather-data-fetching.md`):**
- ⚠ `python3` does NOT exist on this Windows setup — use `python` instead
- ⚠ git-bash `/tmp/` and Windows Python temp dir are DIFFERENT — never save files in `/tmp/` and read them from Python
- ⚠ Safe: use `execute_code` (avoids all path issues) or save to `~/` (resolves in both environments)

## User Location

云却 is located in **Guangzhou, Guangdong, China** (confirmed via QQ location card: 天河智慧城第一小学).
Timezone: Asia/Shanghai.

When geolocating Chinese IPs: **always use ip-api.com** (not ipinfo.io — it maps Chinese mobile IPs to wrong cities).

When the user asks for location-aware information (weather, news, recommendations),
default to **广州天河区** unless they specify otherwise.

## Platform Limitations for Media/File Attachments

### `hermes send MEDIA:` — Supported Platforms

The `MEDIA:<path>` syntax works on: **telegram, discord, matrix, weixin, signal, yuanbao**.

**⚠ Feishu does NOT support MEDIA: syntax.** Despite some documentation listing it, in practice `MEDIA:/path` in a response does NOT deliver the file/image to Feishu. Always use the Feishu REST API two-step flow (tenant token -> upload -> send) for images and files on Feishu (see `references/feishu-file-upload.md`).

**NOT supported on:** QQ Bot, Slack, Email, SMS, and several others.

When `MEDIA:` is not supported by the target platform, use the platform's direct REST API instead (see `references/feishu-file-upload.md` for Feishu).

### Feishu Image/File Upload

Feishu requires a **two-step flow** — upload the file first, then send the message with the returned file_key:

1. Get a tenant access token via `https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal`
2. Upload the file to `https://open.feishu.cn/open-apis/im/v1/files` (for files) or `im/v1/images` (for images)
3. Send the message with the returned `file_key` to `https://open.feishu.cn/open-apis/im/v1/messages`

**Prerequisite:** The Feishu app must have the `im:resource` permission enabled in the Feishu Developer Console. See `references/feishu-file-upload.md` for full steps.

**⚠ CRITICAL: ID Type Mismatch**

Feishu has two ID types used for sending — **do not mix them up:**

| Prefix | Type | `receive_id_type` |
|--------|------|------------------|
| `oc_`  | chat_id (DM session) | `chat_id` |
| `ou_`  | open_id (user) | `open_id` |

Passing an `oc_` ID with `receive_id_type=open_id` causes **`invalid open_id`** errors.
**Use `receive_id_type=chat_id`** with the `oc_`-prefixed value found in gateway logs.

**Known issue:** Feishu open_ids are app-scoped. If the Feishu app was reconfigured (e.g. migrated from OpenClaw to Hermes), the user's open_id changes. Ask the user to DM the bot first to establish a new open_id. The chat_id (`oc_`) stays stable across app reconfigurations.

### QQ Bot — Text Only

QQ Bot supports text messages and rich text (markdown/ark messages) but **does NOT** support arbitrary file/image attachments through `hermes send`. For sending images/files to QQ, use the QQ Bot REST API directly:
- Token: `https://bots.qq.com/app/getAppAccessToken`
- Message: `https://api.sgroup.qq.com/v2/users/{openid}/messages`
- Auth: `Authorization: QQBot {token}`

#### ⚠ Critical: Use Python, NOT bash curl, for Chinese text

When sending Chinese text via the QQ Bot API, **bash curl will mangle the encoding** and produce mojibake (乱码). Always use Python with `requests` library:

```python
import requests, time, os

# Read credentials from .env
env_path = os.path.expandvars("$LOCALAPPDATA\\hermes\\.env")
with open(env_path) as f:
    for line in f:
        if line.startswith("QQ_APP_ID="):
            app_id = line.split("=", 1)[1].strip()
        elif line.startswith("QQ_CLIENT_SECRET="):
            client_secret = line.split("=", 1)[1].strip()

# Step 1: Get access token
token_resp = requests.post("https://bots.qq.com/app/getAppAccessToken",
    json={"appId": app_id, "clientSecret": client_secret})
token = token_resp.json()["access_token"]

# Step 2: Send message (pass via json=, NOT manually constructing JSON string)
user_openid = "CA8F4A9F59F6F80DAAF5DE4F674EB2C5"  # 云却's QQ open ID
resp = requests.post(
    f"https://api.sgroup.qq.com/v2/users/{user_openid}/messages",
    headers={"Authorization": f"QQBot {token}"},
    json={
        "content": "你的中文消息 💧",
        "msg_type": 0,
        "msg_seq": int(time.time())
    }
)
```

**Key:** `requests.post(..., json=payload)` handles UTF-8 encoding correctly. bash curl's string interpolation in JSON bodies causes mojibake with Chinese characters.

## Notes

- `hermes send` runs from any context (desktop CLI, not just gateway) — no running gateway required for bot-token platforms
- The `"sent"` output means success. Exit code 0 = success, 1 = delivery/backend error, 2 = usage error
- **Discover targets** with `hermes send --list` to find available platform + chat combinations
- **Home channel** for `hermes send` can be set via env vars like `QQBOT_HOME_CHANNEL=<chat_id>` or config `qqbot.home_channel: <chat_id>`
- IP geolocation in China: ip-api.com is reliable; ipinfo.io gives wrong results for Chinese mobile IPs (see `references/ip-geolocation-china.md`)

## References

- `references/ip-geolocation-china.md` — Reliable vs unreliable IP geolocation services for Chinese mobile IPs
- `references/feishu-file-upload.md` — Full Feishu file/image upload flow with API endpoints and troubleshooting
- `references/weather-data-fetching.md` — Weather data API (wttr.in), `execute_code` pattern, Windows path pitfalls
