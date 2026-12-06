# QQ Bot API 调用参考

## 获取 Access Token

```python
import requests

resp = requests.post(
    "https://bots.qq.com/app/getAppAccessToken",
    json={"appId": APP_ID, "clientSecret": CLIENT_SECRET}
)
# 注意：参数是 appId（小驼峰），不是 app_id（下划线）
```

## 发送 C2C 消息

```python
# API 基础地址
API_BASE = "https://api.sgroup.qq.com"

# 发送文本消息（主动发送，非回复）
resp = requests.post(
    f"{API_BASE}/v2/users/{open_id}/messages",
    headers={
        "Authorization": f"QQBot {access_token}",
        "Content-Type": "application/json",
        "X-Union-Appid": APP_ID
    },
    json={
        "content": "消息内容",
        "msg_type": 0,           # 0=文本
        "msg_seq": 1,            # 消息序列号（重要！不是 msg_id）
    }
)
```

## 关键区别

| 概念 | 说明 |
|------|------|
| `msg_id` | ❌ 仅在回复消息时使用（被动回复） |
| `msg_seq` | ✅ 主动发送时必须有的序列号（递增整数） |
| `msg_type: 0` | 纯文本 |
| `msg_type: 2` | Markdown（需开通） |

## 错误码

| 错误 | 原因 |
|------|------|
| `40034024` 请求参数msg_id无效 | 主动发送不需要传 msg_id |
| `40011002` 不支持的调用 | Token URL 或参数格式错误 |

## 参考

- 适配器源码: `gateway/platforms/qqbot/adapter.py`
- 常量: `gateway/platforms/qqbot/constants.py`
