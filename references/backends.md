# 小队执行环境：当前 Agent 原生优先，外部 Harness 显式选择

## 选路

每次启用小队、每个角色只选一个执行环境：

| 条件 | 执行环境 |
| --- | --- |
| 默认，无需先做完整预检 | **当前 Agent／Harness 原生子 Agent** |
| 用户明确点名 PI、WorkBuddy、Kimi Code、ZCode 或 codexhost | **codexhost 外部 Thread** |
| 派遣结果状态不明 | **先读取/查重，不切换执行环境重跑** |
| 当前角色不可用 | 暂停受影响路线，使用已批准配置或请用户决定 |

正常派遣不跑预检。当前 Codex 角色异常或用户点名检查时，运行 `py -3 scripts/preflight.py magpie`；
只有明确选择外部 Harness 后才运行 `py -3 scripts/preflight.py codexhost`：

```powershell
py -3 scripts/preflight.py codexhost
py -3 scripts/preflight.py magpie
```

脚本内部只做只读检查，成功时返回每个角色可选的完整模型标识与思考档，失败时只返回简短原因。
加 `--json` 可供其他脚本消费；加 `--role wf-explorer` 可只查一个角色。详细命令输出不进主对话。

Codex Host 的检查口径是 Host 可连，以及本次所需 Harness、模型、思考档可用。
当前 Codex 的原生角色由 Magpie 配置，但 Magpie 不是另一个执行后端。检查口径是 `codexAgentsV1=true`、
`multi_agent_v2=false`、Codex 角色目录中的 `wf-*.toml` 模型与思考档，以及禁止继续派人的角色约束。

模型匹配取标识最后一个 `/` 后的完整名称：`prefix/api/kimi-k3` 匹配 `kimi-k3`，
但不匹配 `kimi-k3.1-pro`。派遣时使用脚本返回或 Harness 目录里的**完整模型标识**，
不要删掉 `magpie/api/` 等前缀，也不要只传模糊关键字。

`codexhost` 不在 PATH 时先试 `$env:CODEXHOST_CLI_PATH`。静态检查通过不代表旧会话已热加载角色，
也不证明实际运行参数正确；实测与静态检查分开报告。

## 当前可用基线（2026-11-26）

- 就绪：`codex`、`pi`、`workbuddy`；`deepseek-harness`、`kimi-code`、`zcode` 保留备用
- 未安装/不可用：Claude Code、OpenCode、Cursor CLI、Grok、Qoder 等
- `pi` 虽显示 ready，但默认模型是 `unknown/unknown`，不进入小队
- PI 已核实支持 DeepSeek V4.1 Flash 与 GLM-5.3；Codex 支持 K3.1 Pro。
- **WorkBuddy 的 Magpie 自定义模型以 `custom-local:` 前缀识别**：`custom-local:Kimi K3` 和 `custom-local:DeepSeek V4.1 Flash`；显示名末尾没有 `-1`。`kimi-k3-1` 和不带前缀的 `deepseek-v4.1-flash` 是 WorkBuddy 内置模型，不是用户的 Magpie 配置。不得把“内置可用”当作“用户已配置”，也不得自动换成内置模型。新增模型须先由用户在 Magpie 中配置并出现在该自定义列表，再更新角色映射。
- DSH、Kimi Code、ZCode 的模型 ID 仍走 `magpie/...`；Magpie 目前仍是这些 Harness 的模型网关

> 当前 Codex 使用 Magpie 配置的 `wf-*` 角色，不代表调用了外部 Agent。
> DSH/Kimi/ZCode 的模型路由与当前原生路径是两件事，不混为“后端回退”。

## Kimi Code MCP 前置检查

Kimi Code 的 Magpie 搜索走独立的 stdio `magpie-search`，不经过 hub 的
`find_tools`/`call_tool`。这是唯一需要在派遣前额外检查的 Harness；其他
Harness 仍保持“正常派遣不跑预检”。

首次在本机派遣 `kimi-code`、升级 Kimi 后，或 Kimi 报 MCP 工具缺失时：

```powershell
py -3 scripts/ensure_kimi_mcp.py --check
py -3 scripts/ensure_kimi_mcp.py --apply
```

检查只读；`--apply` 只补 `magpie-search` 并备份 `mcp.json`，不改 hub、模型、
登录或其他服务器。Kimi 需为 2.8.0+（当前可用 canary），详细背景与验证见
[kimi-mcp.md](kimi-mcp.md)。

## 外部 Harness 备选映射（仅显式选择）

| 角色 | Harness | 模型 | 思考档 |
| --- | --- | --- | --- |
| `wf-explorer` | `pi` | `magpie/api/deepseek-v4.1-flash` | `high` |
| `wf-executor` | `pi` | `magpie/api/deepseek-v4.1-flash` | `high` |
| `wf-designer` | `workbuddy` | `custom-local:Kimi K3` | 工具默认 |
| `wf-reviewer` | `pi` | `magpie/api/glm-5.3` | `high` |
| `wf-advisor` | `workbuddy` | `custom-local:Kimi K3` | 工具默认 |

主 Agent 和默认子 Agent 都是当前会话所属 Harness，不使用这张外部表。只有用户明确选择“方案二”或其他跨 Harness 配置时，才按本表制定计划；专项规划会话与外部执行环境仍需计划授权。

## codexhost 派遣契约

1. 在任务的 `work/` 或 `_temp/` 下写 UTF-8 明文任务文件，至少包含目标、范围、
   角色允许产物与禁止动作、写入清单、入口线索、完成标准、验证命令和返回格式；开头放 [roles.md](roles.md) 中对应角色的提示。
   单列“工作流契约”：业务 `SKILL.md` 绝对路径、适用 `AGENTS.md`、当前阶段、必须停点、禁止继续派人。
2. 用 `动词 + 具体对象/结果` 作为独立 `task-name`；不用内部阶段、角色或技术配置充当用户可读标题，默认挂到当前会话：

```powershell
codexhost delegate start `
  --harness pi `
  --task-file "D:\...\work\agent-team\wf-explorer-01.md" `
  --task-name "查明开发库与费用" `
  --cwd "D:\...\项目" `
  --model magpie/api/deepseek-v4.1-flash `
  --thinking high `
  --parent-thread $env:CODEX_THREAD_ID `
  --watch true `
  --format json
```

3. 保存返回的 Thread 引用（`codex://threads/<id>` 或 bare ID），并在本次小队记录中写清
   角色、后端、Harness、模型、思考档和 Thread。
4. 用 `codexhost thread wait <thread> --timeout-ms 600000 --format json` 等待终态；
   `timedOut=true` 只是检查点，线程仍在运行。不要把超时当失败。
5. 如果返回 `pendingQuestions`，用 `thread read` 查看问题：任务范围内可自行回答的，
   用 `thread answer` 回答；需要用户决策、额外授权或敏感信息的，停下来问用户。
6. 用 `thread read --view result` 取最终结果；需要上下文时用
   `--view messages --from/--to`，不要导出整个 Thread 作为日常做法。
7. 返工用 `thread send <thread> --message-file <file>`；中途停止用 `thread cancel`。
   线程忙时不要假设消息会排队，按帮决定 `--steer true` 或 `--interrupt`。
8. 回读结果后，主 Agent 检查 diff、越界、测试是否被弱化，并亲自运行约定验证。
9. 读取 Thread 元数据或可得运行记录，核对实际模型/思考档；证据不足写“未验证”。
10. 记录 `createdAt`／`updatedAt` 和可读到的 `totalTurns`；它们只用于检查点判断。

`codexhost 0.25.1` 不提供上下文 token 用量、剩余额度、单 Turn 工具调用数或强制压缩开关。
Harness 原生自动压缩只能作为异常兜底，不能作为会话可继续的证明。达到结构收尾条件或
Harness 明确报限时后，按 [长任务接力 SOP](sops/handoff.md) 保存证据并新开 Thread。

需要隔离写入时，可以给 executor 加 `--worktree <branch>`；工作流不会自动合并或清理
worktree，主 Agent 在验收后自行处理。

## 安全边界

- `delegate start` 没有 `--permission-mode`；不能保证外部 Harness 只读。
  Explorer/Reviewer 必须在任务文件中明确“不得创建、修改、移动或删除文件”，Designer 必须明确
  “设计交付即停，不做生产实现”，
  派完仍要检查工作区。
- 外部 Agent 不继承当前对话、Codex 工具或 `fork_turns` 语义；任务文件必须自包含。
- 外部 Agent 不得继续派子 Agent；提示中写明“Do not spawn subagents. Return to the parent.”
- 外部 Harness 可能触发自己的审批或登录窗口；这不是任务失败，但需要用户处理时停止等待。
- 本工作流不虚构强制只读：设计者与顾问的角色限制也是任务契约，主 Agent 必须回读实际差异。
- 不把密钥、登录凭据或私有 token 写进任务文件；只写需要的环境说明。

## 返回当前 Agent 原生路径

外部 Harness 已被明确选择后，出现以下情况先报告；只有计划已批准返回当前 Agent 原生路径，且确认没有创建子线程时才切换：

- `codexhost` 版本低于 `0.24.0`，Host 不可连，或 `RUNTIME_UNREACHABLE`
- 目标 Harness `notInstalled`、`unavailable`、`error`
- `delegate start` 明确失败且未创建 Thread，或外部 Harness 无法完成登录/审批
- 用户明确要求回到当前 Codex 的 `wf-*` 自定义角色

返回结果模糊、请求超时或 Thread 已创建但等待/读取失败时，先查询原 Thread，不能换后端重复执行。

返回后：

1. 运行 `py -3 scripts/preflight.py magpie`；只有思考档被界面保存冲掉时才运行
   `py -3 scripts/ensure_agent_effort.py --apply`，不要每次修改角色文件。
2. 用 Codex 原生 V1 通道派遣；角色仍为 `wf-explorer` / `wf-executor` /
   `wf-designer` / `wf-reviewer` / `wf-advisor`。
3. 已经启动的 codexhost 线程先等待或取消并收集结果，不要在未告知用户的情况下
   用另一套 Agent 重跑同一任务。

外部 Thread 与当前原生路径不得静默混用或重复执行；未获计划授权的外部 Harness 不是故障回退选项。
