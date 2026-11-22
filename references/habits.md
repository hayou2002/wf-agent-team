# 小队调度 · 个人偏好

## 主工作台

主 Agent 跟随**用户当前实际使用的 Agent、会话和模型**，可以是任意 Agent/模型。
需求确认、拆解、方案、最终验收和对外交付都留在当前会话，不因启用小队切换主模型。

## codexhost 主用偏好

- 默认直接用 codexhost 派遣，不做完整预检；失败或用户点名时才跑轻量脚本。
- Explorer/Executor 走 `deepseek-harness`，使用 `magpie/api/deepseek-v4.1-flash`，分别为 `low` / `high`。
- Designer/Advisor 走 `kimi-code`，使用 `magpie/api/kimi-k3`，分别为 `high` / `max`。
- Reviewer 走 `zcode`，使用 `magpie/api/glm-5.3`，思考档 `high`。
- 精确的 Harness/模型/思考档映射以 [backends.md](backends.md) 为准；本文件只记录偏好。

DSH 当前没有非 flash 的 V4.1 条目，因此“DeepSeek V4.1”暂用
`deepseek-v4.1-flash`。Kimi Code 固定 K3，不自动改用 K3.1 Pro；GLM 固定
ZCode 的 GLM-5.3。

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

- 默认零个子 Agent；有明确收益才提议，经用户同意才产生委派费用。
- 每次派遣前都给具体方案并独立获准；第一批之后的每批重新确认，不把施工确认当派遣授权。
- 提问只补用户才知道的目标、背景、验收和边界；一次 1–3 个，附推荐默认值，不问技术名词。
- 小队不可用时继续走单 Agent 业务工作流；模型只有一个也能完成，不把多模型当作完成条件。
- 默认一个角色、一次 Reviewer；最多三路并行，不按文件数量增加角色。
- 大量输入交给 DeepSeek，主 Agent 只接收摘要；Reviewer 只读稳定产物。
- 多个子 Agent 全部结束后合并成一次简短汇报：结果、整体进展、下一步、用户待办；没有待办写“无需操作”。
- codexhost 外部线程不继承当前对话；长任务先写明文任务文件，派出后核对角色、模型和 Thread。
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
- 角色指令使用英文，进度与结果说明使用用户的语言。
