#!/usr/bin/env python3
"""Send a QQ Bot C2C message via the REST API (for one-shot notifications).

Use this when cron job deliver= cannot reach the gateway
(common on desktop). Runs standalone -- no Hermes deps.

Usage:  python send_qq_msg.py <open_id> "<message>"

QQ Bot API endpoints discovered through debugging:
  Token:  POST https://bots.qq.com/app/getAppAccessToken
          Body: {"appId": "...", "clientSecret": "..."}  (camelCase required)
  Send:   POST https://api.sgroup.qq.com/v2/users/{openid}/messages
          Header: Authorization: QQBot {token}
          Body:   {"content": "...", "msg_type": 0, "msg_seq": "..."}
          NOTE:   use msg_seq for new messages; msg_id only for replies
"""
import os, sys, time, requests
from pathlib import Path

def _load_env():
    env = {}
    paths = [
        Path(os.environ.get("HERMES_HOME", "")),
        Path.home() / ".hermes",
    ]
    for base in paths:
        env_file = base / ".env"
        if env_file.exists():
            with open(env_file) as f:
                for line in f:
                    line = line.strip()
                    if "=" in line and not line.startswith("#"):
                        k, v = line.split("=", 1)
                        env[k.strip()] = v.strip()
    return env

env = _load_env()
app_id = (os.environ.get("QQ_APP_ID") or env.get("QQ_APP_ID"))
secret_val = (os.environ.get("QQ_CLIENT_SECRET") or env.get("QQ_CLIENT_SECRET"))

if not app_id or not secret_val:
    print("ERROR: QQ_APP_ID and QQ_CLIENT_SECRET not found")
    sys.exit(1)

open_id = sys.argv[1] if len(sys.argv) > 1 else ""
message = sys.argv[2] if len(sys.argv) > 2 else "Hello from Hermes"

if not open_id:
    print("ERROR: Usage: python send_qq_msg.py <open_id> [message]")
    sys.exit(1)

# Step 1: get access token
resp = requests.post(
    "https://bots.qq.com/app/getAppAccessToken",
    json={"appId": app_id, "clientSecret": secret_val},
    timeout=15,
)
data = resp.json()
if "access_token" not in data:
    print(f"ERROR: token failed: {data}")
    sys.exit(1)
token = data["access_token"]

# Step 2: send C2C message (msg_seq not msg_id!)
body = {
    "content": message[:2000],
    "msg_type": 0,
    "msg_seq": str(int(time.time())),
}
resp = requests.post(
    f"https://api.sgroup.qq.com/v2/users/{open_id}/messages",
    headers={
        "Authorization": f"QQBot {token}",
        "Content-Type": "application/json",
    },
    json=body,
    timeout=15,
)
result = resp.json()
if resp.ok and result.get("id"):
    print(f"SENT id={result['id']}")
else:
    print(f"FAILED: {result}")
