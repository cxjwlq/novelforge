# novelforge

把「拆书规划」与「长篇写作引擎」接进同一个控制台的开源小说工作台。

> **当前状态：M0 骨架（v0.0.1）**。状态机、Bible Pack 校验、CLI 与两个上游适配器的接口已就位；
> `novelforge demo` 可离线跑通全流程，不需要任何 API Key。写作引擎与拆书的真实对接在 M1。

## 它解决什么问题

两件事单独做都不难，难的是接在一起还不出错：

- **想清楚**：参考书拆解 → 世界观 / 角色 / 舞台路线图 / 情节单元 / 逐章章纲（harnessNovel 的强项）
- **写下去且不忘事**：确定性写作循环、上下文压缩、逐章评审、断点恢复（ainovel-cli 的强项）

novelforge 自己不写第三个写作引擎，只做两边都没有的部分：**统一的 Bible 契约 + 状态机 + 控制台 + 文件/子进程边界**。

```
                 ┌──────────────────────────────┐
                 │  novelforge (本仓库, GPL-3.0)  │
  Bible Pack ──▶ │  bible.py   state.py  cli    │ ──▶  drafts/ + state.json
  (唯一大纲源)    │  adapters/harness  adapters/  │
                 └───────┬───────────────┬──────┘
                         │ 子进程/文件    │ 子进程/文件
                 ┌───────▼──────┐ ┌──────▼───────┐
                 │ harnessNovel │ │ ainovel-cli  │
                 │ 拆书/结构规划 │ │ 逐章写作引擎  │
                 └──────────────┘ └──────────────┘
```

许可证边界：只通过子进程与文件/HTTP 交互，**不 import 上游源码**。
harnessNovel 为 GPL-3.0（本仓库同为 GPL-3.0-only），ainovel-cli 为 Apache-2.0（见 `NOTICE`）。

## 快速开始

要求 Python 3.11+。

```bash
pip install -e ".[dev]"

novelforge demo        # 离线跑一遍：draft -> locked -> writing -> done，写入 5 个占位章节
novelforge status demo # 查看进度
novelforge doctor      # 探测环境与两个上游引擎是否已安装
```

`demo` 的产物落在 `~/.novelforge/workspaces/demo/`（可用 `NOVELFORGE_HOME` 改根目录）：

```
workspaces/demo/
├─ bible.yaml        # 唯一大纲事实源（YAML，可手改、可 diff）
├─ state.json        # 阶段、进度、事件历史
└─ drafts/           # 001-雨夜来客.md ... 005-回声.md
```

## 命令

| 命令 | 作用 |
|---|---|
| `novelforge init <书名> [--bible PATH]` | 用 Bible 创建工作区（缺省用内置示例模板） |
| `novelforge validate <PATH>` | 校验 Bible，逐条列出错误，退出码 0 / 2 |
| `novelforge lock [SLUG]` | 校验通过后锁定大纲：`draft -> locked` |
| `novelforge status [SLUG] [--json]` | 查看阶段与进度；`--json` 供脚本/平台薄壳读取 |
| `novelforge demo` | 离线模拟完整流程，不调模型、不花钱 |
| `novelforge doctor` | 探测 Python、工作区与两个上游引擎 |

## Bible Pack v1

`examples/bible.yaml` 是一份完整示例（《黑水镇档案》，5 章）。字段分五块：

| 段 | 内容 | 对应上游 |
|---|---|---|
| `meta` | 书名、一句话前提、题材、目标章数、视角 | 两端共用 |
| `world` | 世界概要、硬规则（力量体系/现实约束）、地点 | harnessNovel 的世界观 |
| `characters` | id / 姓名 / 角色定位 / 欲望 / 缺陷 / 弧光 | 两端共用 |
| `stages[].arcs[].chapters[]` | 舞台 → 情节单元 → 逐章章纲 | 舞台/情节单元来自 harnessNovel；章纲是 ainovel-cli 的输入 |
| `rules` | 统一写作规则（禁令、章末钩子等） | 编译成两端的规则文件（M2） |
| `style` | 文风、语气、禁用词 | 编译到 ainovel-cli 的 `style/voice.md`（M2） |

`systems`（系统流机制层）与 `locations` 为可选字段。

校验规则（`novelforge.validate`）：必填字段非空、`schema_version == 1`、角色 id 唯一且 role 合法、
舞台/情节单元 id 唯一、章序号从 1 起全局连续、规则 id 唯一；`target_chapters` 与实际章数不一致只给 warning。

## 路线图

| 里程碑 | 内容 | 状态 |
|---|---|---|
| **M0** | 仓库骨架、Bible Schema v1 + 校验器、状态机、CLI、适配器接口、demo、CI | ✅ 本版本 |
| **M1** | 接 harnessNovel 拆书产出 Bible；接 ainovel-cli `--headless` 写 3 章；`serve` 出进度页 | 计划中 |
| **M2** | fork ainovel-cli 加 `--bible` 只读大纲模式（硬约束）；统一规则编译；黄金样本回归 | 计划中 |
| **M3** | v0.1 发布：Docker 镜像、安装脚本、平台薄壳 `integrations/workbuddy` | 计划中 |

## 开发

```bash
pip install -e ".[dev]"
pytest -q
```

`integrations/workbuddy/SKILL.md` 是一个可选的平台薄壳说明：删掉它，内核照常运行。

## 许可证

GPL-3.0-only，见 `LICENSE`。上游归属与引用说明见 `NOTICE`。

拆书的参考文本由使用者自行提供；仿写产出与原作结构相似可能带来的版权风险由使用者承担。
