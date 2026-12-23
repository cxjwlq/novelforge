---
name: novelforge
description: 操作 novelforge 开源小说工作台的薄壳说明。把一句话需求翻译成 novelforge 命令，读取 status --json 回显进度。内核不依赖本文件，删掉照常运行。
---

# novelforge 薄壳（平台侧操作员）

你只做四件事：**翻译需求 → 跑命令 → 读 JSON → 回显进度**。
所有创作状态在 `~/.novelforge/workspaces/<slug>/` 的纯文件里，不在对话里。

## 可用命令（M0）

| 用户意图 | 命令 |
|---|---|
| 新建一本书 | `novelforge init "<书名>" [--bible <yaml>]` |
| 检查设定文件 | `novelforge validate <yaml>`（退出码 2＝有错，逐条转述） |
| 确认并锁定大纲 | `novelforge lock <slug>` |
| 看进度 | `novelforge status <slug> --json` |
| 试跑一遍（不花钱） | `novelforge demo` |
| 查环境 | `novelforge doctor` |

## 规则

1. 永远先读 `status --json`，再决定下一步；不要凭对话记忆猜进度。
2. `validate` 的错误逐条原文转述给用户，不要自己改写设定来“绕过”校验。
3. 当前 M0 没有真实写作：用户要写正文时，说明写作引擎在 M1 接入，先 `demo` 演示流程。
4. API Key 只存在用户本机 `.env` / 环境变量，绝不在对话里索要或回显。

## 产物位置

- Bible：`~/.novelforge/workspaces/<slug>/bible.yaml`
- 状态：`~/.novelforge/workspaces/<slug>/state.json`
- 正文：`~/.novelforge/workspaces/<slug>/drafts/`
