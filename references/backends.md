# 小队后端：codexhost 主用，Magpie 回退

## 选路

每次启用小队、每个阶段只选一条后端：

| 条件 | 后端 |
| --- | --- |
| `codexhost` 可用、版本 ≥ `0.24.0`、Host 可连、目标 Harness `ready`、`CODEX_THREAD_ID` 存在 | **codexhost** |
| 任一条件失败，或目标 Harness 不可用/版本过旧 | **Magpie 回退** |
| 两者都不可用 | 主 Agent 自己完成；不宣称小队已启动 |

先跑只读预检：

```powershell
codexhost --version
codexhost host info --format text
codexhost harness inspect deepseek-harness --format compact
codexhost harness inspect kimi-code --format compact
codexhost harness inspect zcode --format compact
$env:CODEX_THREAD_ID
```

`codexhost` 不在 PATH 时先试 `$env:CODEXHOST_CLI_PATH`；该变量也没有时，按
`codexhost-delegation` 技能的要求处理，不猜路径。外部 Harness 的 `status` 必须是
`ready`；`notInstalled`、`unavailable`、`error` 都触发回退。

## 当前可用基线（2026-11-22）

- 就绪：`codex`、`deepseek-harness`、`kimi-code`、`zcode`、`workbuddy`
- 未安装/不可用：Claude Code、OpenCode、Cursor CLI、Grok、Qoder 等
- `pi` 虽显示 ready，但默认模型是 `unknown/unknown`，不进入小队
- DSH 当前只有 `deepseek-v4.1-flash`，没有非 flash 的 V4.1 条目
- DSH、Kimi Code、ZCode 的模型 ID 仍走 `magpie/...`；Magpie 目前仍是这些 Harness 的模型网关

> 这里的“Magpie 回退”只指**调度层**回退到 Codex 原生 V1 + Magpie 角色；
> 不表示已经切断 DSH/Kimi/ZCode 的 Magpie 模型路由。要彻底停用 Magpie，
> 需要另配各 Harness 的原生模型账号。

## 默认角色映射

| 角色 | Harness | 模型 | 思考档 |
| --- | --- | --- | --- |
| `wf-explorer` | `deepseek-harness` | `magpie/api/deepseek-v4.1-flash` | `low` |
| `wf-executor` | `deepseek-harness` | `magpie/api/deepseek-v4.1-flash` | `high` |
| `wf-designer` | `kimi-code` | `magpie/api/kimi-k3` | `high` |
| `wf-reviewer` | `zcode` | `magpie/api/glm-5.3` | `high` |
| `wf-advisor` | `kimi-code` | `magpie/api/kimi-k3` | `max` |

主 Agent 固定为 Codex，不在这张表里。`wf-advisor` 按需派出，不进入标准小队默认流程。

## codexhost 派遣契约

1. 在任务的 `work/` 或 `_temp/` 下写 UTF-8 明文任务文件，至少包含目标、范围、
   入口线索、完成标准、验证命令和返回格式；开头放 [roles.md](roles.md) 中对应角色的提示。
2. 用独立 `task-name` 区分同类任务；默认挂到当前会话：

```powershell
codexhost delegate start `
  --harness deepseek-harness `
  --task-file "D:\...\work\agent-team\wf-explorer-01.md" `
  --task-name "wf-explorer-01" `
  --cwd "D:\...\项目" `
  --model magpie/api/deepseek-v4.1-flash `
  --thinking low `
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

需要隔离写入时，可以给 executor 加 `--worktree <branch>`；工作流不会自动合并或清理
worktree，主 Agent 在验收后自行处理。

## 安全边界

- `delegate start` 没有 `--permission-mode`；不能保证外部 Harness 只读。
  Explorer/Reviewer 必须在任务文件中明确“不得创建、修改、移动或删除文件”，
  派完仍要检查工作区。
- 外部 Agent 不继承当前对话、Codex 工具或 `fork_turns` 语义；任务文件必须自包含。
- 外部 Agent 不得继续派子 Agent；提示中写明“Do not spawn subagents. Return to the parent.”
- 外部 Harness 可能触发自己的审批或登录窗口；这不是任务失败，但需要用户处理时停止等待。
- 不把密钥、登录凭据或私有 token 写进任务文件；只写需要的环境说明。

## 回退到 Magpie

以下任一情况立即回退，并在回复中写明 `backend=magpie` 和原因：

- `codexhost` 版本低于 `0.24.0`，Host 不可连，或 `RUNTIME_UNREACHABLE`
- 目标 Harness `notInstalled`、`unavailable`、`error`
- `delegate start` 失败、Thread 无法等待/读取，或外部 Harness 无法完成登录/审批
- 用户明确要求使用 Magpie 角色或 Codex 原生子 Agent

回退后：

1. 使用 `references/setup.md` 的 Magpie 角色与 `ensure-agent-effort.py --apply` 预检。
2. 用 Codex 原生 V1 通道派遣；角色仍为 `wf-explorer` / `wf-executor` /
   `wf-designer` / `wf-reviewer` / `wf-advisor`。
3. 已经启动的 codexhost 线程先等待或取消并收集结果，不要在未告知用户的情况下
   用另一套 Agent 重跑同一任务。

回退不是失败：它只是同一小队契约的另一条执行路径。不要为了“统一”而静默混用两条后端。
