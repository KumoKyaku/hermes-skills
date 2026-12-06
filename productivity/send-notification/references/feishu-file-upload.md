# Feishu File/Image Upload Flow

## Permission Prerequisite

The Feishu app **must** have the `im:resource` scope granted:

1. Go to https://open.feishu.cn/app → your app → 权限管理
2. Add `im:resource` — 获取与发送图片/文件资源
3. Publish a new version

## ID Types — Critical Distinction ⚠

Feishu has TWO ID types that look nearly identical but are NOT interchangeable:

| Prefix | Type | Meaning | Used for |
|--------|------|---------|----------|
| `oc_`  | **chat_id** | Open Conversation ID — identifies a DM session or group chat | `receive_id_type=chat_id` |
| `ou_`  | **open_id** | Open User ID — identifies a user within an app | `receive_id_type=open_id` |

**Common pitfall:** `oc_` IDs look like user IDs but they are NOT open_ids.
Passing an `oc_` value with `receive_id_type=open_id` returns `invalid open_id`.

**Your values (云却):**
- chat_id: `oc_24926d13d00822cf91659c5f72ab5ed6`
- open_id: `ou_d8fa2857b801871781a540927eb5553e`

Both can be used to send messages, but **use the correct receive_id_type** for each.

## Two-Step Upload + Send Flow

### Step 1: Get Tenant Access Token

```python
import requests
resp = requests.post(
    'https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal',
    json={'app_id': APP_ID, 'app_secret': APP_SECRET}
)
token = resp.json()['tenant_access_token']
```

### Step 2a: Upload Image

```python
with open(image_path, 'rb') as f:
    resp = requests.post(
        'https://open.feishu.cn/open-apis/im/v1/images',
        headers={'Authorization': f'Bearer {token}'},
        files={'image_type': (None, 'message'), 'image': (filename, f, 'image/png')}
    )
image_key = resp.json()['data']['image_key']
```

### Step 2b: Upload File

```python
with open(file_path, 'rb') as f:
    resp = requests.post(
        'https://open.feishu.cn/open-apis/im/v1/files',
        headers={'Authorization': f'Bearer {token}'},
        files={'file_type': (None, 'stream'), 'file_name': (None, filename), 'file': (filename, f, mime)}
    )
file_key = resp.json()['data']['file_key']
```

### Step 3: Send Message

**Option A — Using chat_id (oc_ prefix):**
```python
msg = {
    'receive_id': 'oc_24926d13d00822cf91659c5f72ab5ed6',
    'msg_type': 'image',  # or 'file' for files
    'content': json.dumps({'image_key': image_key})  # or {'file_key': file_key}
}
resp = requests.post(
    'https://open.feishu.cn/open-apis/im/v1/messages?receive_id_type=chat_id',
    headers={'Authorization': f'Bearer {token}'},
    json=msg
)
```

**Option B — Using open_id (ou_ prefix):**
```python
msg = {
    'receive_id': 'ou_d8fa2857b801871781a540927eb5553e',
    'msg_type': 'image',
    'content': json.dumps({'image_key': image_key})
}
resp = requests.post(
    'https://open.feishu.cn/open-apis/im/v1/messages?receive_id_type=open_id',
    headers={'Authorization': f'Bearer {token}'},
    json=msg
)
```

## Known Issue: open_id Cross App

Feishu open_ids are **app-scoped** — the same person gets a different open_id
under each Feishu app. If the bot was migrated from one app to another (or
reconfigured), the old open_id stops working with error `open_id cross app`.

**Fix:** Ask the user to DM the bot. Once the bot receives a message from the
user, the gateway records the new open_id.

## Also Available via `hermes send`

For simpler text-only sends, `hermes send --to feishu:OPEN_ID "message"`
handles auth internally. But `hermes send MEDIA:` may fail on Feishu if
the image_key upload step doesn't complete — in that case fall back to
the direct API flow above.
