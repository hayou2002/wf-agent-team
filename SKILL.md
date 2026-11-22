---
name: wf-agent-team
description: "需要子 Agent、并行协作或小队模式时先走这条:主 Agent 先提议,用户同意后按 Explore → Plan → Execute → Verify → Review 验收,按需加入设计、精简与会诊。触发场景:用户说「开启小队模式」「派子 Agent」「并行探索/执行/审查」「用团队完成这个任务」。默认通过 codexhost 派遣外部 Agent,codexhost 不可用时回退 Codex 原生 V1 + Magpie 角色;简单问答、小查小改直接办理,不用于绕过授权自动组队或代替具体业务工作流。"
license: MIT
metadata:
  version: "0.2.0"
  compatibility: "codexhost delegation primary; native Codex V1 + Magpie fallback"
  host: "codex"
---

# 小队调度

主 Agent 始终是 Codex，负责需求、拆解、衔接和最终验收；子 Agent 只承担边界明确、确有收益的部分。
**主 Agent 不外包给其他 Harness；未经用户同意，不启动小队或临时单项派遣。**

## 两个后端

- **codexhost（默认）**：通过 `codexhost-delegation` 技能调用
  `codexhost delegate start`，创建独立 Thread；支持 `wait/read/send/cancel/watch`、
  父 Thread、独立 worktree。适合把任务交给 DeepSeek Harness、Kimi Code、ZCode/GLM。
- **Magpie 回退**：codexhost 不可用时，回到现有 Codex 原生 **V1** 子 Agent +
  Magpie `.codex/agents/wf-*.toml`。回退规则见 [setup.md](references/setup.md)。

一次任务只走一条后端，不在同一阶段混用。选路、预检和命令契约见
[backends.md](references/backends.md)。

> 注意：codexhost 主用替换的是**派遣层**；DSH/Kimi/ZCode 当前的模型 ID 仍是
> `magpie/...`，Magpie 仍是这些 Harness 的模型网关。要完全停用 Magpie 模型层，
> 需要另配各 Harness 的原生账号/模型，不属于这次调度适配的范围。

## 先选业务，再选是否组队

先按 `wf-vibecode`、`wf-design`、`wf-study`、`wf-github-ops`、`wf-newapi-manager`
等业务工作流确定怎么做，再由本工作流决定谁来执行。普通问答、已知位置的小查小改直接办理。

主 Agent 判断有收益时，先用 2–3 句说明：为什么值得组队、选哪种模式、派哪些角色、
预计派遣几轮。用户回复「开启」「可以」后才派；用户主动点名小队模式或子 Agent 即为本次授权。
用户拒绝或没有回复时，主 Agent 在权限允许的范围内自己完成，不暗中派发。

授权后发送：

```text
👾 已开启小队模式。
本次分工：<角色>：<任务>；预计 <数量> 轮派遣。
```

每次实际派遣前，再用一句话说明本次派谁、用什么后端、做什么；目标 Harness 未就绪、
角色映射缺失或后端不可用时停止该路派遣并报告，不用通用 Agent 冒充指定角色。

## 四种用法

| 用法 | 什么时候 | 固定顺序与裁剪 |
| --- | --- | --- |
| 直接办理 | 普通问答、少量检索、改法明确的小任务 | 主 Agent 独立完成，不显示小队提示 |
| 标准小队 | 跨模块实现、重要修复、探索与执行确有独立收益 | Explore → 主 Agent 定方案 → Execute → 主 Agent 验证 → Review → 验收 |
| 完整小队 | 重要改动、准备提交、用户要求精简或完整团队 | 标准小队在 Review 前加入 Simplify；精简后有改动则派全新 Reviewer 终审 |
| 专项小队 | 设计、资料分析、单项审查、复杂决策 | 保留有收益的阶段，说明跳过项；不为了凑齐角色增加调用 |

标准小队默认执行一次 `wf-reviewer`。只有纯资料整理、无可审查产物等低风险专项任务可以跳过，
并说明理由。已知代码位置可跳过 `wf-explorer`；没有实质改动不执行 `Simplify`。

## 角色与产出

**主工作台只用 Codex。** 默认的 codexhost 映射如下；回退时改用 Magpie 的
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

- **主 Agent 留在 Codex**：不把统筹、需求确认、最终验收交给外部 Harness。
- **先预检，再派遣**：确认 codexhost 版本、Host、目标 Harness 和父 Thread；任何一项失败就整段回退 Magpie，并说明原因。
- **只用指定后端**：codexhost 路径统一走 `codexhost-delegation` 技能，不另写一套 CLI；回退路径才使用 Codex 原生 V1 + Magpie 角色。
- **一个目标一个归属**：每个写入目标只派一个 `wf-executor`；只有互不依赖且文件范围不重叠的任务才并行。
- **最少人数**：默认一个子 Agent；增加人数必须由独立问题、子系统或审查视角支持，不按文件数量拆人。
- **最多三路并行**：同时活动的子 Agent 或外部线程不超过 3 个；不能并行就串行。
- **不再套娃**：子 Agent 或外部 Harness 不得继续派子 Agent；任务分解变化时返回主 Agent。
- **外部 Agent 不继承上下文**：codexhost 任务必须写成自包含的明文任务文件；不能假设它看过当前对话。
- **只读不是沙箱**：`delegate start` 没有权限模式参数；Explorer/Reviewer 的只读靠角色提示和派后 diff 检查，不能宣称已强制只读。
- **问题归用户**：外部线程出现需要用户决策、额外授权或敏感信息的问题时，停下来问用户；不要替用户回答。
- **结果必须验收**：回读 Thread、检查工作区 diff、亲自运行真实测试；外部 Agent 自报完成不等于验收通过。
- **高风险留在主线程**：发布、部署、删除数据、线上配置、付费与对外动作按原业务工作流停点执行，不交给子 Agent 自行决定。
- **两轮止损**：同一任务最多两轮返工；仍无实质进展就停止，汇报事实与已排除方向，必要时提议 `wf-advisor`。

## 专项技能怎么接

- 外部派遣和线程生命周期统一交给 `codexhost-delegation`；本工作流负责角色、模型、任务契约和验收，不重复它的命令说明。
- `oil-explore`、`oil-plan`、`oil-code-review`、`oil-bug-fix` 负责各自的专项规范；小队中不重复执行它们的自动派遣。
- 方案挑刺由 `wf-reviewer` 或按需选择的 `wf-advisor` 承担；代码审查由 `wf-reviewer` 承担。
- 回退到 Magpie 时，使用 [setup.md](references/setup.md) 的角色恢复和 `ensure-agent-effort.py --apply` 预检。

## 个人配置与环境

角色映射、模型与成本偏好见 [habits.md](references/habits.md)。
codexhost 与 Magpie 两条后端的预检、命令和恢复见 [backends.md](references/backends.md)
与 [setup.md](references/setup.md)。技能依赖清单见 [environment.md](references/environment.md)。

## 详细步骤

派发契约、标准/完整/专项小队步骤、线程等待、并行与返工判据见
[playbook.md](references/playbook.md)。
