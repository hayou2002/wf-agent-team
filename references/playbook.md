# 小队调度 · 详细步骤

## 名词速查

- **主 Agent**：用户当前实际使用的 Agent、会话和模型，持续与用户沟通、拆解任务并验收结果。
- **后端**：本次小队使用的派遣通道，`codexhost` 或 `magpie`。
- **Thread**：codexhost 为外部 Harness 创建的独立会话；用 `codex://threads/<id>` 引用。
- **子 Agent**：在独立上下文中完成一项明确任务的 Codex Host 外部 Thread，
  或回退时承载 Magpie `wf-*` 自定义角色的 V1 子 Agent；不包括 Codex 自带无前缀角色。
- **写入归属**：某个执行者本次允许修改的文件范围；不同执行者不能同时拥有同一范围。
- **Simplify**：在行为不变的前提下删除无价值的复杂度，不是顺手重构。
- **返工**：针对同一任务、同一验收标准的后续修正；更换已确认方案属于新任务。

## 1. 判断是否值得派遣

主 Agent 先完成业务工作流要求的初步判断，再核对是否至少满足一项：

- 大量检索或日志会产生很多中间信息，而主 Agent 只需要摘要。
- 一块边界明确的实现可以独立完成，并能真实验证。
- 两个以上问题可以并行推进，且不会争用同一写入范围。
- 稳定产物存在值得独立检查的风险，或用户明确要求审查。
- 需要 Kimi K3 的视觉长板，或主 Agent 难以胜任的专项判断。

不满足任何一项就直接办理。满足后先按 `SKILL.md` 的“先问清，再提派遣方案”补齐必要背景，
给出完整派遣方案并等待本次明确允许。每次实际派遣都要独立获准；后续批次不能沿用旧授权。

当前批次获准后直接用 `backend=codexhost` 派遣，不先做完整预检。连接失败或用户要求检查时，
按 [backends.md](backends.md) 运行轻量脚本；确认未创建子线程后才回退 `backend=magpie`。
返回状态不明时先查原 Thread，避免换后端重复执行。两者都不可用时由主 Agent 自己完成。

## 2. 组装派发契约

每次派遣只写一项任务，包含：

1. **目标**：要回答的问题或交付的结果。
2. **范围**：项目位置、相关子系统、允许或禁止修改的范围。
3. **入口线索**：已确认文件、现象、日志位置和过往尝试；没有事实就先查，不编造。
4. **完成标准**：用户可感知行为、边界条件和需要的证据。
5. **验证**：从项目配置确认的真实检查；只读任务写“不得修改”。
6. **返回格式**：简报、问题清单或改动报告，不返回原始搜索输出与长日志。
7. **工作流契约**：业务 `SKILL.md` 绝对路径、适用 `AGENTS.md`、当前阶段、必须停点、
   不得继续派人；不能只写“遵循父工作流”。

**codexhost 任务**：落一份 UTF-8 明文任务文件，开头复制 [roles.md](roles.md) 中对应角色提示，
后面追加本次任务和项目路径。外部 Harness 不继承当前对话，任务必须自包含；不要把线程 ID
或内部密钥当任务内容。

**Magpie 回退任务**：沿用 V1 明文任务；长任务同样落文件，message 写目标摘要、绝对路径和
返回格式。当前工具若是 `agent_type`、`fork_context`、`wait`、`close_agent`，按它调用；
`fork_turns="none"` 对应 `fork_context=false`。不要把 V2 的 `task_name`、`followup_task`
参数形状混进来。

角色自己的执行规范由外部角色提示或 `.codex/agents/wf-*.toml` 提供，但业务工作流路径、
项目规则与本次停点必须在每次任务中明确写出。

## 3. codexhost 派遣与收口

统一通过 `codexhost-delegation` 技能执行，不另写一套线程协议。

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

收到 Thread 后先登记：`role`、`backend=codexhost`、`harness`、`model`、`thinking`、
`thread`、`task-file`。然后：

1. `codexhost thread wait <thread> --timeout-ms 600000 --format json`。
2. `timedOut=true` 是检查点，不代表失败；继续等待或先做不依赖它的工作。
3. `pendingQuestions` 出现时，先用 `thread read` 看问题；任务范围内可答的用
   `thread answer`，需要用户决策或额外授权的停下来问用户。
4. 终态后用 `thread read --view result` 取结果；必要时再用 `--view messages`
   查看最近 Turn。不要默认导出整个 Thread。
5. 返工用 `thread send <thread> --message-file <file>`；停止用 `thread cancel`。
6. 主 Agent 回读工作区，检查 diff、越界、测试弱化，并亲自运行验证。
7. 用可得的 Thread 元数据或运行记录核对实际模型/思考档；没有证据就标“未验证”。

外部线程不继承 Codex 上下文，也没有 `fork_turns`。不要假设它看过当前对话。

## 4. Magpie 回退派遣

1. 运行 `py -3 scripts/preflight.py magpie` 确认 V1、角色、模型与思考档。
2. 只有思考档漂移时才运行 `py -3 scripts/ensure_agent_effort.py --apply`。
3. 按 `wf-explorer` / `wf-executor` / `wf-designer` / `wf-reviewer` / `wf-advisor`
   取角色；角色缺失或实际模型不对时停止该路派遣并报告，不用通用角色顶替。
   严禁使用 Codex 自带的无 `wf-` 前缀角色，即使临时指定模型也不算 Magpie 回退。
4. 默认 `fork_context=false`；只有短简报无法承载近期决定时，才继承最少必要回合。
5. 同一角色同一任务返工时续接原 Agent；独立第二意见新建 Agent。

## 5. 标准小队

1. **Explore**：需要大量定位时先提探索批次方案，获准后派一个 `wf-explorer`，只回答一个独立问题。存在真正独立的子系统时才增加。
2. **Plan**：主 Agent 汇总事实，按 `oil-plan` 确定方案、验收点、非目标和写入归属。
3. **Execute**：施工方案明确后，先汇报探索结果与当前进展，再提执行批次方案并获重新允许；
   才派 `wf-executor`。一个目标一个写入归属。小改由主 Agent 直接做也可以。
4. **Verify**：主 Agent 检查实际差异、越界、测试是否被弱化，并亲自运行约定的验证。
5. **Review**：产物稳定且独立审查确有收益时，先提审查批次方案并获重新允许，
   才派一个全新 `wf-reviewer`。按 `oil-code-review` 审查指定范围，不预设必须找到问题。
6. **验收**：主 Agent 回读重要问题，选择修复或说明不采纳的理由；通过后回到原业务工作流交付。

默认 Explore/Execute 用 `deepseek-harness`，Review 用 `zcode`；设计专项才用 `kimi-code`。

## 6. 完整小队与 Simplify

在标准小队的 Verify 之后、Review 之前执行：

1. 精简方案单独获准后，派 `wf-reviewer` 只读检查本次改动与相关文档，寻找有证据的重复、冗余分支和职责混乱。
2. 主 Agent 只采纳能保持行为、错误处理、安全与兼容性的建议；等价性不确定就不改。
3. 主 Agent 或明确写入归属的 `wf-executor` 实施精简，并重新运行验证。
4. 精简后有文件变化，重新提终审方案并获允许后，派全新 `wf-reviewer` 对最终差异做正确性与遗漏终审。
5. 精简后没有文件变化，若原任务已包含正确性审查，可由同一 `wf-reviewer` 给出最终结论。

Simplify 不为了缩短文件而拆分，不删除有效防护，不扩大到整个仓库。

## 7. 专项小队

- **视觉设计**：`wf-designer` 负责方向或约定设计产物；普通逻辑交给主 Agent 或 `wf-executor`，
  最终由 `wf-design` 验证。默认 Harness 为 `kimi-code`，模型 K3。
- **资料分析**：`wf-explorer` 只回摘要与出处；教学判断、学习记录和最终讲解由主 Agent 负责。
- **单项审查**：主 Agent 说明范围后派 `wf-reviewer`，不强行增加 Explore 或 Execute。
- **复杂决策**：`wf-advisor` 不继承对话，按次选择；默认 Kimi Code K3 + `max`。

## 8. 并行、续接与停止

- 并行前写下每路的问题、读取范围、写入范围和 Thread；最多三路。
- codexhost 外部线程可以并行；任一写入范围重叠就改为串行。需要隔离时可给 executor
  加 `--worktree <branch>`，但工作流不自动合并或清理 worktree。
- 主 Agent 可以继续做不依赖子任务结果的工作，不提前把未确认结论当事实。
- 同批多个子 Agent 全部到终态后统一汇报，不让用户逐个追 Thread：每个角色一句结果，
  再写整体进展、主 Agent 接下来做什么、用户需要做什么；无用户待办明确写“无需操作”。
  详细日志、Thread 与证据默认折叠或按需查看，失败和需授权的问题不能藏在详情里。
- 同批返回后的“继续派人”必须附下一批方案并等待新授权；用户不批准时由主 Agent 自己续做。
- 返工续接同一角色、同一后端、同一 Thread（Magpie 用同一 Agent）；独立第二意见必须新开。
- 两轮返工仍无实质进展：停止重复尝试，按 `oil-bug-fix` 整理复现、事实与已排除方向，向用户报告。
- 角色缺失、目标模型失败、外部线程无法等待或结果无法核实：不自动换通用 Agent，
  不宣称完成；报告后由用户决定是否回退或更换角色。

## 9. 验收清单

- 记录本次 `backend`、Harness、模型、思考档和 Thread/Agent。
- 任务在外部 Thread 或子 Agent 会话中以明文出现；没有依赖未传递的对话上下文。
- 实际模型与思考档尽量以 Harness 报告、Thread 记录或真实请求核对，不只听模型自述；
  无法取得证据时明确标“未验证”，不能因请求参数正确就宣称实测一致。
- 外部 Agent 没有继续派 Agent，没有越权执行高风险动作。
- Explorer/Reviewer 没有改文件；若发生写入，先停止、保留证据并按越界处理。
- 写入范围无冲突，未覆盖用户或其他 Agent 的改动。
- 重要结论有文件、日志、测试或真实界面证据。
- 审查后的改动已重新验证；报告哪些检查实际运行、哪些未运行。
- Magpie 回退时没有出现 `gAAAAAB...`、空 Payload 或串到其他任务。
