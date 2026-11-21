# Codex 原生小队 · 个人偏好

## 角色模型

| 角色 | 模型 | 思考档 | 配置位置 |
| --- | --- | --- | --- |
| Explorer | `api/deepseek-v4.1-flash` | `low` | 全局角色目录中的 `Explorer.toml` |
| Executor | `api/deepseek-v4.1-flash` | `high` | 全局角色目录中的 `Executor.toml` |
| Designer | `api/kimi-k3` | `high` | 全局角色目录中的 `Designer.toml` |
| Reviewer | `api/glm-5.3` | `high` | 全局角色目录中的 `Reviewer.toml` |
| ExpertAdvisor | 按次选择 | 按次选择 | 全局角色目录中的 `ExpertAdvisor.toml` |

主 Agent 推荐使用 `api/kimi-k3.1-pro`，但不作为小队启用条件。当前主模型可以是四个可用模型中的任意一个。
首版不创建 Lead 角色，不在任务中途静默更换统筹模型。

## 成本与效率

- 默认零个子 Agent；有明确收益才提议，经用户同意才产生委派费用。
- 默认一个角色、一次 Reviewer；最多三路并行，不按文件数量增加角色。
- 大量输入交给 DeepSeek，主 Agent 只接收摘要；Reviewer 只读稳定产物。
- 所有角色默认不继承聊天历史；返工续接原角色，独立第二意见才新建。
- 不在 Codex 内重复建设用量统计，统一使用 Magpie 查看第三方模型用量。

## 维护

- 更换模型时同时修改对应全局 TOML 和本表，再在新会话核对实际角色、模型与思考档。
- 角色文件中的固定模型与思考档优先于临时派发参数；ExpertAdvisor 故意不固定。
- `default.toml` 哨兵只保留可选模板，不默认启用；它不能节省调用，也不是权限边界。
- 角色指令使用英文，进度与结果说明使用用户的语言。
