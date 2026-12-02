# 小队调度 · 安装与恢复

本工作流默认使用**当前 Agent 原生 V1 + Magpie 配置的 `wf-*` 角色**。
主 Agent 和子 Agent 都属于当前 Agent／Harness；外部 Harness 只有用户明确点名才承担子任务。

## 当前 Codex 原生默认

- 使用 `.codex/agents/` 中的 `wf-explorer`、`wf-executor`、`wf-designer`、`wf-reviewer`、`wf-advisor`。
- 模型与思考档由 Magpie 配置，但执行环境仍是 Codex，不是“Magpie 后端”。
- 正常派遣不检查 Codex Host、PI、WorkBuddy 或其他外部 Harness；角色异常时才按需检查原生配置。
- 下文“Magpie 回退”是历史资料标题，实际内容就是当前原生角色的安装与维护。

## codexhost 外部 Harness（仅显式选择）

### 依赖

- codexhost `>= 0.24.0`（2026-11-24 实测 `0.25.1`）
- `codexhost-delegation` 技能（本机共享技能）
- 可用的外部 Harness：`deepseek-harness`、`kimi-code`、`zcode`
- 当前 Codex 会话存在 `CODEX_THREAD_ID`，用于把子 Thread 挂到父会话

### 按需轻量预检

```powershell
py -3 scripts/preflight.py codexhost
py -3 scripts/preflight.py codexhost --role wf-explorer --json
```

正常派遣不运行这些检查。`codexhost` 不在 PATH 时先试 `$env:CODEXHOST_CLI_PATH`。
Host 无法连接、目标 Harness/模型/思考档不可用时，先确认没有子线程再回退。

### 当前实测（2026-11-22）

- 已就绪：`codex`、`deepseek-harness`、`kimi-code`、`zcode`、`workbuddy`
- 未安装/不可用：Claude Code、OpenCode、Cursor CLI、Grok、Qoder 等
- DSH 模型：`magpie/api/deepseek-v4.1-flash`、`magpie/api/kimi-k3.1-pro`、
  `magpie/api/kimi-k3`、`magpie/api/glm-5.3`；默认 `deepseek-v4.1-flash`
- Kimi Code 模型：`magpie/api/deepseek-v4.1-flash`、`magpie/api/kimi-k3.1-pro`、
  `magpie/api/kimi-k3`；默认 `kimi-k3`
- Kimi Code 的 Magpie 搜索另需直连 `magpie-search`；首次安装/升级后运行
  `py -3 scripts/ensure_kimi_mcp.py --check`，失败再 `--apply`。详见
  [kimi-mcp.md](kimi-mcp.md)。
- ZCode 模型：`magpie/api/glm-5.3`；默认 `glm-5.3`

当前 DSH 没有非 flash 的 V4.1 条目；本工作流的 DeepSeek V4.1 暂用
`deepseek-v4.1-flash`。Kimi 固定 K3，GLM 固定 GLM-5.3。

### 派遣

通过 `codexhost-delegation` 技能执行 `delegate start`、`thread wait/read/send/cancel`。
完整命令与线程契约见 [backends.md](backends.md)；角色提示见 [roles.md](roles.md)。

不要把 `--permission-mode` 写进命令：当前 `delegate start` 没有这个参数。
Explorer/Reviewer 的只读是任务约束，不是强制沙箱；派完必须检查 diff。

`codexhost 0.25.1` 的派遣/线程命令没有上下文上限、压缩开关或工具调用统计参数。
长任务依靠 `thread list` 的创建/更新时间、`thread read` 的可读轮次、Git 状态和真实测试
证据判断收尾；不可见的 token 用量不臆造阈值。接力规则见 [handoff.md](sops/handoff.md)。

## 原生角色安装与维护（原“Magpie 回退”资料）

### 已安装内容

- Magpie 资源库 › 子代理中的 `wf-explorer`、`wf-executor`、`wf-designer`、
  `wf-reviewer`、`wf-advisor`，由 Magpie 写入 `.codex/agents/`；
  `design-reviewer` 只供 `wf-design` 使用。
- 角色名统一带 `wf-` 前缀，用来和 Codex 自带的 `Explorer`、`Executor`、`Designer`、
  `Reviewer`、`ExpertAdvisor` 区分；自带角色没有个人配置的模型和思考档，不用于当前原生路径。
- **禁止把 Codex 自带角色当 Magpie 角色**：即使临时给它指定模型也不允许。
  当前原生路径只调用上表五个 `wf-*` 自定义角色；工具由 Codex 承载不改变角色的配置归属。
- 全局配置将同时活动的子 Agent 限制为 3 个：
  `[agents]` 下的 `max_concurrent_threads_per_session = 3`。
- `default-sentinel.toml.example` 只是可选模板，未安装为默认角色。

### 思考档与 Magpie 保存

Magpie 的角色编辑器只有“模型”字段，没有思考档。角色 TOML 里的
`model_reasoning_effort` 是在界面之外补上的，在 Magpie 里重新保存该角色会被冲掉，
角色就退回默认强度。描述里写“低思考/高思考”只是文字，不改变运行参数。

每次回退先跑只读检查：

```text
py -3 scripts/preflight.py magpie
py -3 scripts/ensure_agent_effort.py --apply
```

只有检查指出思考档漂移时才运行第二条；它只修正五个 wf 角色，不重写模型或角色正文。

不装会话启动钩子：改 `hooks.json` 会改动受信任哈希，每次启动都要重新授权，成本高于收益。

2026-11-22 实测：`wf-explorer` 跑最小任务后，路由日志为 `api/deepseek-v4.1-flash` +
`effort: low`，同时主会话仍为 `high`，说明角色级思考档生效。改动前的角色副本在
`%USERPROFILE%\.config\magpie\backups\20261122-agent-effort\`。

### 权限事实

- 子 Agent 继承主会话的沙箱、审批、服务提供方和工具权限。
- 角色文件不能单独把主会话改成只读；Explorer 和 Reviewer 的只读来自角色指令与任务契约。
- 角色文件中的固定模型与思考档优先于临时派发值；ExpertAdvisor 不固定这两项。
- 本工作流使用 `wf-advisor`，固定 `api/kimi-k3` + `max`；Codex 自带 `ExpertAdvisor` 不属于本工作流。
- 新增或修改角色后需要新建任务或重启 Codex；当前任务的角色表不会可靠地热更新。

### 第三方模型必须走 V1

Codex Multi-Agent V2 会把 `spawn_agent`、`send_message`、`followup_task` 的任务体封装为
`InterAgentCommunication`。OpenAI 后端可在服务端解封；第三方 Responses 提供商可能收到
Fernet 密文或空 Payload。`fork_turns="none"` 和临时指定模型都不能解除封装。

本机配置：

- Magpie `codexAgentsV1 = true`，对应“Codex subagents on any model”。
- Codex 配置的 `[features]` 下设置 `multi_agent_v2 = false`。
- Magpie 生成的 Codex 模型目录中，四个第三方模型均为 `multi_agent_version = "v1"`。
- 配置后新开 Codex 会话；旧会话不会热切换。模型目录可能被 Magpie 重新生成，复发时先检查目录和开关。

V1 工具可能是延迟加载的 `spawn_agent`、`wait`、`close_agent`，参数使用 `agent_type` 与
`fork_context`；按当前工具架构执行，不照搬 V2 参数。

2026-11-21 实测：独立 DeepSeek 新会话调用 V1 Explorer，明文任务“只回复明文收到”成功返回“收到”。
此前 V2 会话中 message 已为 `gAAAAAB...`，且实际模型错误继承主模型。

依据：openai/codex#36586（第三方提供商任务丢失）与 yetone/magpie#2245（官方兼容开关与新会话要求）。
不尝试解密或绕过服务端封装。

## 恢复

1. 先恢复当前 Agent 的原生 `wf-*` 角色；只有明确使用外部 Harness 时才安装 codexhost
   `>= 0.24.0`，确认 `codexhost-delegation` 技能存在并检查对应 Harness。
2. 按 [environment.md](environment.md) 恢复四个专项技能。
3. 按 [habits.md](habits.md) 的原生角色表恢复配置，按需跑一次
   `ensure-agent-effort.py --apply` 补思考档；只填写模型标识，不写凭据。
4. 恢复全局并发上限 3，保持可选哨兵未启用。
5. 在新会话核对角色表、实际运行模型与思考档；缺角色时停止该路派遣，不用通用角色替代。

## 本次验证

- 2026-11-21：工作流 `check` 与严格 `validate` 均通过，五个业务工作流各登记一个引用。
- 新会话 `wf-explorer`（Magpie 回退）实测：`api/deepseek-v4.1-flash`、`low`，返回 `ROLE_LOAD_OK`。
- 新会话 `wf-reviewer`（Magpie 回退）实测：`api/glm-5.3`、`high`，返回 `GLM_REVIEWER_OK`。
- 2026-11-22：codexhost `0.24.0` 的 `delegate start` 与 `thread wait/read/send/cancel`
  帮助已核对；`deepseek-harness`、`kimi-code`、`zcode` 均为 `ready`。
- 2026-11-22：已完成 codexhost 最小只读派遣冒烟。DSH explorer 使用
  `magpie/api/deepseek-v4.1-flash` + `low`，读取 `README.md` 后返回正确摘要；
  Thread `32f2b950-4643-4c57-995a-fb118a23df8c` 状态 `completed`，
  `pendingQuestions` 为空，目标文件 SHA-256 前后一致，项目目录无新增修改。

## 回退本次联动

修改前副本保存在
`%USERPROFILE%\.config\magpie\library\skill-workspaces\wf-agent-team-workspace\skill-snapshot`。
回退时先比较当前内容，保留制作期间产生的其他更新，再逐项恢复入口、引用和版本，不整目录覆盖。

## 2026-11-22 本轮验证边界

- Codex Host DSH `wf-explorer` 最小只读派遣通过；返回的 `configuration.effective`
  为 `magpie/api/deepseek-v4.1-flash` + `low`，子 Agent 正确复述主 Agent、免完整预检和只读契约。
- 当前 Codex 桌面会话的 Magpie `wf-explorer` 原生调用仍被 V2 封装为密文，已中止，
  不计为 Magpie 运行通过；角色本身选的是 Magpie 自定义角色，不是 Codex 自带无前缀角色。
- 曾通过 Codex Host 外层 Thread 探查 Magpie V1，因不符合“子 Agent 不继续派人”的调度边界，
  已取消且不作为验证证据。当时的顺序是 Codex Host 优先，现已改为当前 Agent 原生优先。

以上是历史实测记录，不代表当前选路；现行默认是当前 Agent 原生，用户明确选择外部 Harness 时才使用 Codex Host。
