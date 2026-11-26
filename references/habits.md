# 小队调度 · 个人偏好

## 中文与阶段沟通

- 思考、分析、任务说明、进度和结果均用中文；代码、命令、路径、模型 ID 和 Harness 名保留原文。
- 开始一系列相关操作前，用 1–2 句说明当前阶段、整组动作和目标产出，不在每个小动作后汇报。
- 默认用一条聊天进度报告表达“整体位置 + 新结果 + 子任务摘要 + 剩余步骤 + 用户待办”；只有阶段变化才新增一条，同阶段不重复。
- 不要求用户打开独立网页；原生子 Agent 入口用于看细节，不能代替主 Agent 对整体计划的说明。每项用“具体任务 + 正在做什么 + 是否需要你”，不显示内部调度术语。
- 进度报告保留引用块左侧竖线；子任务换行缩进，以灰底角色名、加粗结论和一句补充呈现，不使用角色 Emoji 或几何图标。
- 轮询、等待、测试启动、准备复核等监控动作不向用户汇报；无新事实不重复“仍在处理”。
- 多个子 Agent 由主控统一汇总；子 Agent 只向主控报告关键节点，不分别对用户刷屏。
- 具体触发点与模板按 [communication.md](communication.md) 执行，此处是个人偏好摘要。

## 主工作台

主 Agent 跟随**用户当前实际使用的 Agent、会话和模型**，可以是任意 Agent/模型。
需求确认、拆解、方案、最终验收和对外交付都留在当前会话，不因启用小队切换主模型。
默认直接办理，不主动评估组队；确有独立收益才提议，用户对本次明确分工方案同意前不创建任何子 Agent。

## codexhost 主用偏好

- 默认直接用 codexhost 派遣，不做完整预检；失败或用户点名时才跑轻量脚本。
- Explorer/Executor 走 `pi`，使用 `magpie/api/deepseek-v4.1-flash`，默认 `high`；简单探索可按次降为 `low`。
- Designer/Advisor 走 `workbuddy`，使用 `custom-local:Kimi K3`，思考档跟随工具默认。
- 设计执行走 `workbuddy` + `custom-local:DeepSeek V4.1 Flash`，独立会话接收设计契约。
- WorkBuddy 的 Magpie 自定义模型仅允许 `custom-local:Kimi K3` 与 `custom-local:DeepSeek V4.1 Flash`；显示名末尾没有 `-1`。`kimi-k3-1` 和不带前缀的 `deepseek-v4.1-flash` 是内置模型，不属于用户配置，不得自动替换或推荐为已配置模型。
- Reviewer 走 `pi`，使用 `magpie/api/glm-5.3`，思考档 `high`；只承担简单审查，高风险审查升级 ZCode。
- 精确的 Harness/模型/思考档映射以 [backends.md](backends.md) 为准；本文件只记录偏好。

默认队伍为“方案二”：规划偏好 Codex + Kimi K3.1 Pro；探索与执行为 PI + DeepSeek V4.1 Flash；设计为 WorkBuddy + Kimi K3；设计执行为 WorkBuddy + DeepSeek V4.1 Flash；简单审查为 PI + GLM-5.3。方案一“日常通用队”保留备用。

个人机器配置见 `habits/teams.local.json`，不进 Git。主控不会自动切换当前会话模型；专项 Codex 规划会话仍需单独获准。

`wf-advisor` 不进入标准小队默认流程；只有用户同意、复杂决策或两轮返工仍无进展时才派。

## Magpie 回退角色

codexhost 不可用时，沿用现有 `agents/*.toml` 与 Magpie 资源库：

| 角色 | 模型 | 思考档 |
| --- | --- | --- |
| `wf-explorer` | `api/deepseek-v4.1-flash` | `low` |
| `wf-executor` | `api/deepseek-v4.1-flash` | `high` |
| `wf-designer` | `api/kimi-k3` | `high` |
| `wf-reviewer` | `api/glm-5.3` | `high` |
| `wf-advisor` | `api/kimi-k3`（允许保留其他 Magpie 前缀） | `max` |

回退路径的思考档写在角色 TOML 的 `model_reasoning_effort`；在 Magpie 里重新保存角色
会冲掉它。回退时先跑 `scripts/preflight.py magpie`，有漂移才用 `scripts/ensure_agent_effort.py --apply`。
模型按最后一个 `/` 后的完整名称匹配，实际派遣保留完整前缀。命令见 [setup.md](setup.md)。

## 成本与效率

- 模型证据、榜单快照与推荐规则见 [model-evidence.md](model-evidence.md)。具体 Team 搭配见本目录的 `teams.local.json`；正文映射和该文件需一起更新。
- 默认使用一套协作骨架，按环节调节成本和质量；不要把“省钱队”和“攻坚队”执行成互相冲突的规则。
- 用户给可用模型时只从中推荐；未提供时按任务和预算推荐，并标出未配置与可能收费的能力。
- 默认零个子 Agent；有明确收益才提议，经用户同意才产生委派费用。
- 每次派遣前都给具体方案并独立获准；第一批之后的每批重新确认，不把施工确认当派遣授权。
- 提问只补用户才知道的目标、背景、验收和边界；一次 1–3 个，附推荐默认值，不问技术名词。
- 小队不可用时继续走单 Agent 业务工作流；模型只有一个也能完成，不把多模型当作完成条件。
- 默认一个角色、一次 Reviewer；最多三路并行，不按文件数量增加角色。
- 大量输入交给 DeepSeek，主 Agent 只接收摘要；Reviewer 只读稳定产物。
- 多个子 Agent 的结果合并成阶段卡：结果、整体进展、下一步、用户待办；没有待办写“无需操作”。
- codexhost 外部线程不继承当前对话；长任务先写明文任务文件，派出后核对角色、模型和 Thread。
- 一个 Thread 只做一件事；一次切片、集成或评审完成就短交接并换新 Thread，不在同一长会话无限续。
- 同 Thread 最多返工一次；第二次返工、连续两轮无进展或 Harness 报限时先收尾。
- 交接只写目标、Git 状态、改动、真实测试、后台进程、未解决项和禁区；不写整段对话、secret 或 token。
- 上下文 token 和工具调用数当前不可观测；不伪造数值阈值，只按结构节点和 Harness 明确信号收尾。
- 回退到 Magpie 时，第三方模型只用 V1；配置变更后新开会话。
- 模型用量优先看各 Harness 自己的用量页；Magpie 仍是 DSH/Kimi/ZCode 的模型网关时，
  可在 Magpie 查看第三方模型用量。不在 Codex 内重复建设统计。

## 维护

- 换 codexhost 角色映射：改 [backends.md](backends.md) 和本表，先用
  `codexhost harness inspect <id>` 确认模型与思考档仍存在。
- 换 Magpie 回退角色：在 Magpie 资源库里改角色，跑一次
  `ensure-agent-effort.py --apply`，再同步本表。
- `wf-advisor` 在 codexhost 路径固定 K3；如果需要临时换更强模型，按次传
  `--model` / `--thinking`，不要改默认表。
- 角色提示见 [roles.md](roles.md)；不要在两套后端里改变同一角色的职责边界。
- 角色提示可保留既有英文执行约束；实际分析、进度与结果说明使用中文。
- 榜单采集只写本地快照，不提交；模型、Harness 或思考档变更后重新核对推荐，不沿用旧结论。
