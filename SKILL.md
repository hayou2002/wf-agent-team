---
name: wf-agent-team
description: "需要子 Agent、并行协作或小队模式时先走这条:当前主 Agent 先提议,用户同意后按 Explore → Plan → Execute → Verify → Review 验收,按需加入设计、精简与会诊。触发场景:用户说「开启小队模式」「派子 Agent」「并行探索/执行/审查」「用团队完成这个任务」。默认直接通过 codexhost 派遣外部 Agent,失败时回退 Codex 原生 V1 + Magpie 角色;简单问答、小查小改直接办理,不用于绕过授权自动组队或代替具体业务工作流。"
license: MIT
metadata:
  version: "0.4.0"
  compatibility: "codexhost delegation primary; native Codex V1 + Magpie fallback"
  host: "codex"
---

# 小队调度

**主 Agent 就是用户当前实际使用的 Agent、会话和模型**，不限定为 Codex；它负责需求、拆解、衔接和最终验收，子 Agent 只承担边界明确、确有收益的部分。
**主 Agent 不外包给其他 Harness；每次实际派遣前都必须先给出方案，并取得用户对该次派遣的明确允许。**

## 先问清，再提派遣方案

小队是可选增强，不是业务工作的起点。主 Agent 先按业务工作流弄清用户要做什么，
再决定是否值得派人。业务工作流没有 `wf-agent-team`、脚本或子 Agent 也能完整运行和交付。

提派遣方案前，先反向向用户补齐**代码与现有资料查不到、又会改变做法**的信息：

- 目标与优先级：最想先得到什么结果，什么可以以后做。
- 必要背景：现有流程、使用对象、已有材料、之前尝试过什么。
- 验收与边界：怎样算做好，哪些行为、数据、权限、费用或外部系统不能碰。

先查现场再问，一次问完，默认 1–3 个问题；只问用户能回答的产品与背景问题，
不问库名、协议、参数、模型 ID 等技术细节。每个问题附 AI 推荐默认值，允许用户回复“按推荐来”。
用户已提供的信息不重复问；需求清楚时不为了形式反问。信息不足且没有安全默认值时，
**不得用派遣代替需求澄清**。用户说“直接做”时，复述理解与假设，再进入派遣方案确认。

### 派遣方案模板

每次派遣前都用日常话给出以下方案，不用角色名和 Harness 名代替任务说明：

```text
这次要完成：<用户能感知的结果>
我已了解：<关键背景、验收点与边界>
建议这样分工：<本次派谁做什么；主 Agent 自己做什么>
为什么值得派人：<节省检索时间、独立并行或独立审查中的实际收益>
本次派遣：<一批或明确列出的并行批次；每批角色、任务、模型/思考档放技术详情>
进度安排：<当前阶段 → 本批返回后的阶段 → 后续预计阶段>
需要你确认：<是否按这个方案派遣；技术细节默认按推荐>
```

方案同时给主 Agent 直接完成的替代路径。用户明确回复“可以／同意／按方案派”后才执行；
沉默、只确认业务需求、只确认施工单或笼统说“继续”不等于允许派遣。

**一批一授权**：方案可以描述后续计划，但允许只覆盖当前明确列出的这一批。
第一批完成后，先汇报结果、整体进展、下一步和用户待办，再给下一批派遣方案并重新等待允许。
同批并行派遣共用一次授权；同一线程的返工、追加角色、追加批次、扩大范围或改变模型都重新确认。
用户主动点名“派子 Agent／开启小队”只代表同意讨论与规划，仍需确认具体方案后才实际派遣。

## 两个后端

- **codexhost（默认，直接派遣）**：通过 `codexhost-delegation` 技能调用
  `codexhost delegate start`，创建独立 Thread；支持 `wait/read/send/cancel/watch`、
  父 Thread、独立 worktree。不先做完整预检；连接失败或用户要求检查时才跑轻量脚本。
- **Magpie 回退**：codexhost 不可用时，通过 **V1 明文通道**调用 Magpie 写入的
  `wf-*` 自定义角色。这里的执行承载是 Codex 原生工具，角色与模型配置归 Magpie；
  严禁选用 Codex 自带的无前缀角色。回退规则见 [setup.md](references/setup.md)。

一次任务只走一条后端，不在同一阶段混用。选路、预检和命令契约见
[backends.md](references/backends.md)。

> 注意：codexhost 主用替换的是**派遣层**；DSH/Kimi/ZCode 当前的模型 ID 仍是
> `magpie/...`，Magpie 仍是这些 Harness 的模型网关。要完全停用 Magpie 模型层，
> 需要另配各 Harness 的原生账号/模型，不属于这次调度适配的范围。

## 先选业务，再选是否组队

先按 `wf-vibecode`、`wf-design`、`wf-study`、`wf-github-ops`、`wf-newapi-manager`
等业务工作流确定怎么做，再由本工作流决定谁来执行。普通问答、已知位置的小查小改直接办理。

用户拒绝或没有回复派遣方案时，主 Agent 回到单 Agent 业务工作流，在权限允许范围内自己完成，
不暗中派发，也不把“没有小队”当成任务阻塞。

授权后发送：

```text
👾 已开启小队模式。
本次分工：<角色>：<任务>；预计 <数量> 轮派遣。
```

每次实际派遣前，再用一句话说明本次派谁、用什么后端、做什么；目标 Harness 未就绪、
角色映射缺失或后端不可用时停止该路派遣并报告，不用通用 Agent 冒充指定角色。
这条提醒发生在方案获准之后，不能代替方案确认。

## 四种用法

| 用法 | 什么时候 | 固定顺序与裁剪 |
| --- | --- | --- |
| 直接办理 | 普通问答、少量检索、改法明确的小任务 | 主 Agent 独立完成，不显示小队提示 |
| 标准小队 | 跨模块实现、重要修复、探索与执行确有独立收益 | Explore → 主 Agent 定方案 → Execute → 主 Agent 验证 → Review → 验收 |
| 完整小队 | 重要改动、准备提交、用户要求精简或完整团队 | 标准小队在 Review 前加入 Simplify；精简后有改动则派全新 Reviewer 终审 |
| 专项小队 | 设计、资料分析、单项审查、复杂决策 | 保留有收益的阶段，说明跳过项；不为了凑齐角色增加调用 |

`wf-reviewer` 只用于高风险、跨模块、安全/数据/权限或用户点名的稳定产物；普通改动由主 Agent 验收。
已知代码位置跳过 `wf-explorer`；没有实质改动不执行 `Simplify`。所有派遣仍须逐批获准。

## 角色与产出

**主工作台跟随当前会话。** 默认的 codexhost 映射如下；回退时改用 Magpie 的
`wf-*` 角色，职责名相同。

| 角色 | 默认 Harness | 模型 | 思考档 | 什么时候派 | 返回什么 |
| --- | --- | --- | --- | --- | --- |
| `wf-explorer` | `deepseek-harness` | `magpie/api/deepseek-v4.1-flash` | `low` | 大量代码、日志或资料检索 | 主要位置、关系、证据与简短结论，不修改文件 |
| `wf-executor` | `deepseek-harness` | `magpie/api/deepseek-v4.1-flash` | `high` | 目标、完成标准与写入归属已经明确 | 约定范围内的改动、验证结果与未完成事项 |
| `wf-designer` | `kimi-code` | `magpie/api/kimi-k3` | `high` | 新建或大改视觉方向、页面与交互设计 | 设计方向或约定产物，不接管普通业务逻辑 |
| `wf-reviewer` | `zcode` | `magpie/api/glm-5.3` | `high` | 标准小队稳定产物、用户点名审查或高风险结果 | 有位置证据的问题清单；无问题也如实报告 |
| `wf-advisor` | `kimi-code` | `magpie/api/kimi-k3` | `max` | 高影响决策、专项判断或两轮返工仍无进展 | 独立判断、依据、不确定性与建议 |

当前 DSH 目录只暴露 `deepseek-v4.1-flash`；本工作流里的“DeepSeek V4.1”暂指该模型。
Kimi Code 使用 K3，GLM 使用 ZCode 的 GLM-5.3。角色提示词见 [roles.md](references/roles.md)。

## 调度硬规则

- **主 Agent 留在当前会话**：不把统筹、需求确认、最终验收交给外部 Harness。
- **默认直接派遣**：不在每次派遣前检查版本、Host 和全部 Harness。连接失败或用户点名检查时，用 `scripts/preflight.py` 返回简短结果；只有确认没有创建子线程才回退，状态不明先查重。
- **模型与思考档写死到每次派遣**：不继承主 Agent 的模型；按角色表显式传值，不能用会话默认值代替。
- **业务工作流随任务下发**：任务文件列出必须读取的业务 `SKILL.md`、适用的 `AGENTS.md`、当前阶段、写入范围与停点；子 Agent 不得自行改用其他业务工作流。
- **只用指定后端**：codexhost 路径统一走 `codexhost-delegation` 技能，不另写一套 CLI；回退路径才使用 Codex 原生 V1 + Magpie 角色。
- **禁止 Codex 自带角色**：不得派遣 `Explorer`、`Executor`、`Designer`、`Reviewer`、
  `ExpertAdvisor` 等无 `wf-` 前缀角色。Magpie 路径只接受 `wf-explorer`、`wf-executor`、
  `wf-designer`、`wf-reviewer`、`wf-advisor`；缺少自定义角色就停止该路，不用自带角色顶替。
- **一个目标一个归属**：每个写入目标只派一个 `wf-executor`；只有互不依赖且文件范围不重叠的任务才并行。
- **最少人数**：默认一个子 Agent；增加人数必须由独立问题、子系统或审查视角支持，不按文件数量拆人。
- **最多三路并行**：同时活动的子 Agent 或外部线程不超过 3 个；不能并行就串行。
- **不再套娃**：子 Agent 或外部 Harness 不得继续派子 Agent；任务分解变化时返回主 Agent。
- **外部 Agent 不继承上下文**：codexhost 任务必须写成自包含的明文任务文件；不能假设它看过当前对话。
- **只读不是沙箱**：`delegate start` 没有权限模式参数；Explorer/Reviewer 的只读靠角色提示和派后 diff 检查，不能宣称已强制只读。
- **问题归用户**：外部线程出现需要用户决策、额外授权或敏感信息的问题时，停下来问用户；不要替用户回答。
- **结果必须验收**：回读 Thread、检查工作区 diff、亲自运行真实测试；外部 Agent 自报完成不等于验收通过。
- **核验实际配置**：记录请求的模型/思考档；能从 Thread、日志或运行信息核对实际值就核对，拿不到证据时标为“未验证”，不得把请求值冒充实测值。
- **全部返回后统一汇报**：多个子 Agent 全部到终态后，用简短清单呈现各角色结果、整体进展、下一步和“用户现在需要做什么”；没有待办明确写“无需操作”，详细证据按需展开。
- **下一批重新获准**：汇报后如需继续派人，给新的具体方案并等待允许；不得沿用上批授权。
- **高风险留在主线程**：发布、部署、删除数据、线上配置、付费与对外动作按原业务工作流停点执行，不交给子 Agent 自行决定。
- **两轮止损**：同一任务最多两轮返工；仍无实质进展就停止，汇报事实与已排除方向，必要时提议 `wf-advisor`。

## 专项技能怎么接

- 外部派遣和线程生命周期统一交给 `codexhost-delegation`；本工作流负责角色、模型、任务契约和验收，不重复它的命令说明。
- `oil-explore`、`oil-plan`、`oil-code-review`、`oil-bug-fix` 负责各自的专项规范；小队中不重复执行它们的自动派遣。
- 方案挑刺由 `wf-reviewer` 或按需选择的 `wf-advisor` 承担；代码审查由 `wf-reviewer` 承担。
- 回退到 Magpie 时，使用 [setup.md](references/setup.md) 的角色恢复和轻量预检；模型标识保留 Magpie 前缀，按完整末段匹配。

## 个人配置与环境

角色映射、模型与成本偏好见 [habits.md](references/habits.md)。
VibeCode 的按需接入、单 Agent 降级与进度框架见
[场景 SOP 索引](references/sops/index.md) 中的 VibeCode 协作 SOP。
codexhost 与 Magpie 两条后端的预检、命令和恢复见 [backends.md](references/backends.md)
与 [setup.md](references/setup.md)。技能依赖清单见 [environment.md](references/environment.md)。

## 详细步骤

派发契约、标准/完整/专项小队步骤、线程等待、并行与返工判据见
[playbook.md](references/playbook.md)。
