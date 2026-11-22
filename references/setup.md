# Codex 原生小队 · 安装与恢复

本工作流明确依赖 Codex 原生子 Agent，不是跨宿主通用技能。

## 已安装内容

- Magpie 资源库 › 子代理中的 `wf-explorer`、`wf-executor`、`wf-designer`、`wf-reviewer`、`wf-advisor`，
  由 Magpie 写入 `.codex/agents/`；`design-reviewer` 只供 `wf-design` 使用。
- 角色名统一带 `wf-` 前缀，用来和 Codex 自带的 `Explorer`、`Executor`、`Designer`、`Reviewer`、
  `ExpertAdvisor` 区分；自带角色没有个人配置的模型和思考档，不用于本工作流。
- 全局配置将同时活动的子 Agent 限制为 3 个：`[agents]` 下的 `max_concurrent_threads_per_session = 3`。
- 五个业务工作流已增加按需入口；全局路由已指向真实技能目录。
- `default-sentinel.toml.example` 只是可选模板，未安装为默认角色。

## 思考档与 Magpie 保存

Magpie 的角色编辑器只有“模型”字段，没有思考档。角色 TOML 里的
`model_reasoning_effort` 是在界面之外补上的，在 Magpie 里重新保存该角色会被冲掉，
角色就退回默认强度。描述里写“低思考/高思考”只是文字，不改变运行参数。

每次启用小队前跑一次（幂等，正常时只打印“正常”，不改文件）：

```text
python "%USERPROFILE%\.config\magpie\library\skill-workspaces\wf-agent-team-workspace\tools\ensure-agent-effort.py" --apply
```

不装会话启动钩子：改 `hooks.json` 会改动受信任哈希，每次启动都要重新授权，成本高于收益。
预检作为派遣前的一步执行即可，不需要额外授权。

2026-11-22 实测：`wf-explorer` 跑最小任务后，路由日志为 `api/deepseek-v4.1-flash` + `effort: low`，
同时主会话仍为 `high`，说明角色级思考档生效。改动前的角色副本在
`%USERPROFILE%\.config\magpie\backups\20261122-agent-effort\`。

## 权限事实

- 子 Agent 继承主会话的沙箱、审批、服务提供方和工具权限。
- 角色文件不能单独把主会话改成只读；Explorer 和 Reviewer 的只读来自角色指令与任务契约。
- 角色文件中的固定模型与思考档优先于临时派发值；ExpertAdvisor 不固定这两项。
- 新增或修改角色后需要新建任务或重启 Codex；当前任务的角色表不会可靠地热更新。

## 第三方模型必须走 V1

Codex Multi-Agent V2 会把 `spawn_agent`、`send_message`、`followup_task` 的任务体封装为 `InterAgentCommunication`。OpenAI 后端可在服务端解封；第三方 Responses 提供商可能收到 Fernet 密文或空 Payload。`fork_turns="none"` 和临时指定模型都不能解除封装。

本机配置：

- Magpie `codexAgentsV1 = true`，对应“Codex subagents on any model”。
- Codex 配置的 `[features]` 下设置 `multi_agent_v2 = false`。
- Magpie 生成的 Codex 模型目录中，四个第三方模型均为 `multi_agent_version = "v1"`。
- 配置后新开 Codex 会话；旧会话不会热切换。模型目录可能被 Magpie 重新生成，复发时先检查目录和开关。

V1 工具可能是延迟加载的 `spawn_agent`、`wait`、`close_agent`，参数使用 `agent_type` 与 `fork_context`；按当前工具架构执行，不照搬 V2 参数。

2026-11-21 实测：独立 DeepSeek 新会话调用 V1 Explorer，明文任务“只回复明文收到”成功返回“收到”。此前 V2 会话中 message 已为 `gAAAAAB...`，且实际模型错误继承主模型。

依据：openai/codex#36586（第三方提供商任务丢失）与 yetone/magpie#2245（官方兼容开关与新会话要求）。不尝试解密或绕过服务端封装。

## 恢复

1. 按 `environment.md` 恢复四个专项技能。
2. 按 `habits.md` 的模型表在 Magpie 资源库恢复角色，跑一次 `ensure-agent-effort.py --apply` 补思考档；只填写模型标识，不写凭据。
3. 恢复全局并发上限 3，保持可选哨兵未启用。
4. 在新会话核对角色表、实际运行模型与思考档；缺角色时停止该路派遣，不用通用角色替代。

## 本次验证

- 2026-11-21：工作流 `check` 与严格 `validate` 均通过，五个业务工作流各登记一个引用。
- 新会话 `wf-explorer` 实测：`api/deepseek-v4.1-flash`、`low`，返回 `ROLE_LOAD_OK`。
- 新会话 `wf-reviewer` 实测：`api/glm-5.3`、`high`，返回 `GLM_REVIEWER_OK`。
- `wf-executor`、`wf-designer`、`wf-advisor` 已完成 TOML 解析与模型目录核对，未做写入或设计实任务。

## 回退本次联动

修改前副本保存在 Magpie 技能工作区的 `backups/20261121-wf-agent-team/`。
回退时先比较当前内容，保留制作期间产生的其他更新，再逐项恢复入口、引用和版本，不整目录覆盖。
