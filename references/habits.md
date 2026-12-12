# Codex 原生小队 · 个人偏好

## 角色模型

| 角色（Magpie） | 模型 | 思考档 | 配置位置 |
| --- | --- | --- | --- |
| `wf-explorer` | `api/deepseek-v4.1-flash` | `low` | Magpie 资源库 › 子代理，落到 `.codex/agents/wf-explorer.toml` |
| `wf-executor` | `api/deepseek-v4.1-flash` | `high` | Magpie 资源库 › 子代理，落到 `.codex/agents/wf-executor.toml` |
| `wf-designer` | `api/kimi-k3` | `high` | Magpie 资源库 › 子代理，落到 `.codex/agents/wf-designer.toml` |
| `wf-reviewer` | `api/glm-5.3` | `high` | Magpie 资源库 › 子代理，落到 `.codex/agents/wf-reviewer.toml` |
| `wf-advisor` | 按次选择（不写 `model`） | `high` | Magpie 资源库 › 子代理，落到 `.codex/agents/wf-advisor.toml` |
| `design-reviewer` | `api/glm-5.3` | `high` | `wf-design` 交付前专用，不参与常规小队 |

主 Agent 推荐使用 `api/kimi-k3.1-pro`，但不作为小队启用条件。当前主模型可以是四个可用模型中的任意一个。
首版不创建 Lead 角色，不在任务中途静默更换统筹模型。

思考档只能写在角色 TOML 的 `model_reasoning_effort` 行；Magpie 的角色编辑器没有这个字段，
在界面里保存角色会把它冲掉，描述里写“低思考/高思考”不影响运行时。保存后用
`ensure-agent-effort.py --apply` 补回，命令见 [setup.md](setup.md)。

## 成本与效率

- 默认主 Agent 直接做；有明确收益才派一次性子 Agent；T2 多工作流或上下文失控才升级固定小队；高风险动作仍按业务停点确认。
- 扩队前先算上下文账：反复重读、信息量压过决策、两条以上独立工作流，才拆；同文件强耦合、严格串行不拆。
- 共享最小事实包：目标、范围、相关文件、验收、禁改、已确认决策和返回格式；不让子 Agent 猜完整对话。
- 主 Agent 不外包验收：子 Agent 汇报必须回读 diff、命令和真实页面。
- 默认一个角色、一次 Reviewer；最多三路并行，不按文件数量增加角色。
- 大量输入交给 DeepSeek，主 Agent 只接收摘要；Reviewer 只读稳定产物。
- 所有角色默认不继承聊天历史；返工续接原角色，独立第二意见才新建。
- 第三方模型只用 V1；配置变更后新开会话。长任务附明文任务文件，派出后核对子 Agent 任务与真实模型。
- 不在 Codex 内重复建设用量统计，统一使用 Magpie 查看第三方模型用量。

## 维护

- 更换模型时在 Magpie 资源库里改角色，跑一次 `ensure-agent-effort.py --apply` 补思考档，再同步本表。
- 角色文件中的固定模型与思考档优先于临时派发参数；`wf-advisor` 故意不固定模型。
- `default.toml` 哨兵只保留可选模板，不默认启用；它不能节省调用，也不是权限边界。
- 角色指令使用英文，进度与结果说明使用用户的语言。

## 参考

- [怎样用好子 Agent](https://book.oiloil.org/articles/subagent-workflow)
- [为什么不应盲目构建多 Agent 系统](https://book.oiloil.org/articles/dont-build-multi-agents)
- [复杂项目 AI 提效](https://book.oiloil.org/articles/complex-project-ai-efficiency)