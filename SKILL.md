---
name: wf-agent-team
description: "需要子 Agent、并行协作或小队模式时先走这条:主 Agent 先提议,用户同意后按 Explore → Plan → Execute → Verify → Review 验收,按需加入设计、精简与会诊。触发场景:用户说「开启小队模式」「派子 Agent」「并行探索/执行/审查」「用团队完成这个任务」,或其他工作流判断委派确有明显收益。只用 Codex 原生 V1 子 Agent,角色一律取用 Magpie 资源库里的 wf 角色;简单问答、小查小改直接办理,不用于绕过授权自动组队、跨 CLI 委托或代替具体业务工作流。"
license: MIT
metadata:
  version: "0.1.2"
  compatibility: "Codex native subagents with Magpie-managed agent profiles"
  host: "codex"
---

# Codex 原生小队

主 Agent 负责需求、拆解、衔接和最终验收；子 Agent 只承担边界明确、确有收益的部分。
**主模型可以切换，小队规则不变；未经用户同意，不启动小队或临时单项派遣。**

当前使用 Codex 原生 **V1** 通道。开始前按 [setup.md](references/setup.md) 确认 V2 已关闭、模型目录为 V1，并在配置后新建会话；V2 下出现 `gAAAAAB...`、空 Payload 或角色模型被忽略时停止派遣，不把它当成子 Agent 理解失败。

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

每次实际派遣前，再用一句话说明本次派谁、做什么；角色未加载或模型不可用时停止该路派遣并报告，
不使用通用子 Agent 冒充指定角色。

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

角色一律取用 Magpie 资源库里手动创建的 `wf-*` 角色，不使用 Codex 自带的
`Explorer`、`Executor`、`Designer`、`Reviewer`、`ExpertAdvisor`：自带角色没有个人配置的
模型与思考档，混用会让同一职责出现两套行为。角色表、模型和思考档见
[habits.md](references/habits.md)。

| 角色（Magpie） | 什么时候派 | 返回什么 |
| --- | --- | --- |
| `wf-explorer` | 大量代码、日志或资料检索，主上下文会被中间信息淹没 | 主要位置、关系、证据与简短结论，不修改文件 |
| `wf-executor` | 目标、完成标准与文件写入归属已经明确 | 约定范围内的改动、验证结果与未完成事项 |
| `wf-designer` | 新建或大改视觉方向、页面与交互设计 | 设计方向或约定产物，不接管普通业务逻辑 |
| `wf-reviewer` | 标准小队稳定产物、用户点名审查或高风险结果 | 有位置证据的问题清单；无问题也如实报告，不修改被审产物 |
| `wf-advisor` | 高影响决策、主 Agent 难以胜任的专项工作、两轮返工仍无进展 | 独立判断、依据、不确定性与建议；模型与思考档按次选择 |

设计工作流专用的 `design-reviewer` 只由 `wf-design` 在交付前使用，不属于本工作流的常规角色。

## 调度硬规则

- **只用 Magpie 角色**：派遣时按 `wf-explorer` / `wf-executor` / `wf-designer` / `wf-reviewer` / `wf-advisor` 取角色；角色缺失或实际模型不对时停止该路派遣并报告，不用通用角色顶替。
- **派遣前预检**：每次启用小队前运行一次 `ensure-agent-effort.py --apply`（见 [setup.md](references/setup.md)），确认角色思考档没有被 Magpie 保存冲掉；该命令幂等，不需要额外授权。
- **一个目标一个归属**：每个写入目标只派一个 `wf-executor`；只有互不依赖且文件范围不重叠的任务才并行。
- **最少人数**：默认一个子 Agent；增加人数必须由独立问题、子系统或审查视角支持，不按文件数量拆人。
- **最多三路并行**：同时活动的子 Agent 不超过 3 个；不能并行就串行，不省略必要验证。
- **不再套娃**：子 Agent 不继续派子 Agent；任务分解发生变化时返回主 Agent。
- **默认干净上下文**：所有角色默认 `fork_turns="none"`；`wf-executor` 只有短简报无法承载近期决定时才继承最少必要回合。
- **任务必须可读**：V1 参数按实际工具架构填写；若同时支持 `task_name`、`fork_turns`，沿用本契约。长任务先写明文任务文件，message 同时给目标摘要和绝对路径，子 Agent 先回读再执行。
- **续接用于返工**：同一角色同一任务返工时续接原 Agent；需要独立第二意见时新建 Agent。
- **线索不是诊断**：入口文件、故障现象和过往尝试作为线索传递，不强迫子 Agent 接受主 Agent 的猜测。
- **高风险留在主线程**：发布、部署、删除数据、线上配置、付费与对外动作按原业务工作流停点执行，不由子 Agent 自行决定。
- **两轮止损**：同一任务最多两轮返工；仍无实质进展就停止，汇报事实与已排除方向，必要时提议 `wf-advisor`。用户确认的新方案另算新任务。

## 专项技能怎么接

`oil-explore`、`oil-plan`、`oil-code-review`、`oil-bug-fix` 负责各自的专项规范，
本工作流负责授权、角色、模型与派遣。小队中使用这些技能时：

- 不在同一问题上重复执行它们的自动派遣；把需要的子任务交回本工作流统一派出。
- 方案挑刺由 `wf-reviewer` 或按需选择的 `wf-advisor` 承担；代码审查由 `wf-reviewer` 承担。
- 疑难止损先整理复现、事实与已排除方向，再经用户同意派 `wf-advisor`。
- 主 Agent 必须回读证据、检查工作区与真实验证，子 Agent 自报完成不等于验收通过。

## 个人配置与环境

角色模型、思考档与个人偏好见 [habits.md](references/habits.md)。
角色安装、权限事实和恢复方式见 [setup.md](references/setup.md)；技能依赖清单见 [environment.md](references/environment.md)。

## 详细步骤

派发契约、标准/完整/专项小队步骤、并行与返工判据见 [playbook.md](references/playbook.md)。
