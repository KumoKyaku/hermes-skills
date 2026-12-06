---
name: feishu-conversation
description: "Manage Feishu conversations with topic/thread workflow — 主会话 vs 话题模式, '新话题'触发⏳应答, 用户手动创建话题后继续。飞书话题隔离不同任务, 保持主会话干净。"
version: 0.0.1
author: 阿库娅 💧
tags: [feishu, conversation, topic, thread, workflow]
triggers:
  - Message on Feishu
  - User sent "新话题"
  - Feishu topic workflow
  - Conversation management
---

# Feishu Conversation Management

Manage how the agent interacts with the user on Feishu, including the topic/thread workflow for keeping the main session clean.

## Core Convention

### Main Session (主会话)

This is the primary Feishu DM conversation. It's the default channel for all interactions.

- **Normal messages** (no "新话题" prefix) → Work directly as usual
- **Messages containing "新话题"** → Topic workflow (see below)

### Topic Workflow ("新话题")

When the user sends a message containing **"新话题"**, follow this flow:

1. **Detect**: Check if the user's message contains "新话题"
2. **Respond**: Reply with ONLY `⏳` (one emoji, nothing else) — do NOT work on the task yet
3. **Wait**: The user will right-click on the ⏳ message in Feishu → **创建话题** (Create topic)
4. **Work**: Inside the new topic, continue working on the actual task

**Important**:
- Do NOT do the actual work in the main session reply — just ⏳
- The user does NOT need to repeat the task after creating the topic — the original message content and context carry over
- Hermes has global memory, so the new topic session can reference context from the main session and other topics

### Example

```
User: 新话题 帮我写个Python爬虫
  → Assistant: ⏳
  → User: (right-click ⏳ → 创建话题)
  → In topic: Assistant writes the Python crawler
```

## Why This Workflow

- Keeps the main Feishu DM session clean (no unrelated task chatter)
- Each task gets its own topic/thread, isolated from others
- The ⏳ emoji serves as a minimal acknowledgement — the user knows I've seen the message and am ready
- No API calls needed — Feishu topics are created client-side by the user

## Limitations

- Feishu Open API does NOT expose a programmatic endpoint for creating topics/threads (all attempts returned 404)
- The topic creation is a Feishu client feature only (right-click → 创建话题)
- The agent cannot automate the topic creation step — user involvement is required

## Related

- User: 云却 (QQ: 479813005), Feishu chat_id: `oc_24926d13d00822cf91659c5f72ab5ed6`
- Platform: Feishu (Lark) DM
- This workflow is Feishu-specific; other platforms (QQ, Telegram) have their own conversation management patterns
