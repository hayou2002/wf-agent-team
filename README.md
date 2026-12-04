# wf-agent-team

> 当前版本：`0.0.1`（2026-12-04）

<p align="center">
  <img src="./assets/readme/hero.svg" width="100%" alt="wf-agent-team：主 Agent 经用户确认后调度探索、执行、设计、审查与专家角色">
</p>

一套由用户显式启用、跟随当前会话的小队工作流。主 Agent 是用户当前实际使用的 Agent、会话和模型，
始终负责需求、拆解与验收；子 Agent 也在**当前 Agent／Harness 的原生环境**中运行。
Codex 使用原生 V1 + Magpie 配置的 `wf-*` 角色，不通过 codexhost 或其他外部 Harness。

固定搭配：Kimi K3.1 Pro 规划，DeepSeek V4.1 Flash 探索、执行和设计执行，Kimi K3 设计，GLM-5.3 审查与疑难会诊。支持中文阶段沟通、项目计划与逐片审查档案；榜单只用于用户主动研究，不参与派遣。

## 为什么需要它

- **点名才启用**：其他工作流和普通任务不主动提议、评估或派遣；只有用户明确点名才制定计划。
- **计划一次授权**：确认角色、上限、返工和回退后，计划内不再逐批询问，扩大范围才重新确认。
- **主工作台跟随当前会话**：任意 Agent/模型都可统筹，方案和验收不外包。
- **只用当前 Agent**：子任务使用独立上下文但不换软件，减少 CLI、Thread 和状态同步。
- **角色边界互斥**：规划不实现、设计不实现、实现不改设计、审查不修复；主 Agent 负责边界监督，不新增监督者。
- **合并进度，少打扰**：主聊天报告整体位置、新结果、子任务摘要、剩余步骤和用户待办；只有阶段变化才新增。任务名称直接说要办什么事，不用内部阶段术语，不要求另开网页。
- **按个人队伍选 Agent**：个人配置与仓库示例分开，不把某台机器的偏好当作所有用户的默认。
- **结果必须验收**：外部 Agent 的自报不能替代文件检查、真实测试和主 Agent 的最终判断。

## 角色职责

| 角色 | 职责 |
| --- | --- |
| `wf-explorer` | 大量代码、日志与资料的只读探索，只回摘要与证据 |
| `wf-executor` | 在明确写入范围内完成实现和局部验证 |
| `wf-designer` | 视觉方向与界面设计，不做生产实现 |
| `wf-reviewer` | 独立审查稳定产物，不修改被审内容 |
| `wf-advisor` | 按需的复杂决策与止损会诊，不实现 |

主工作台跟随当前会话，不出现在角色表里。个人规划偏好不自动切换当前主会话；Harness、模型与思考档从本机个人配置读取，仓库只提供通用示例，不公开固定某台机器的搭配。

## 原生执行

- Codex 使用 V1 明文 `spawn_agent` 与 `.codex/agents/wf-*.toml`，
  模型和思考档来自 Magpie 角色配置，但执行环境仍是当前 Codex。

完整契约见 `references/playbook.md`；不读取 `references/backends.md` 中的历史外部调度命令。

长任务按需接力：同角色普通下一片和首次返工可续接；角色变化、独立审查、二次返工或 Harness
报上下文限制时，先保存 Git 与真实测试证据，再用一页交接启动新 Thread。

当前原生路径只使用 `wf-*` 自定义角色，禁止用 Codex 自带的 `Explorer`、`Executor`、
`Designer`、`Reviewer`、`ExpertAdvisor` 等无前缀角色。

## 按需裁剪

| 模式 | 流程 |
| --- | --- |
| 实现协作 | 按需 Explore／Execute → 主 Agent 验证 → 按风险 Review |
| 完整审查 | 高风险或最终集成结果独立审查；有实质精简才复验 |
| 专项协作 | 只保留有收益的角色，例如单独设计、资料探索或独立审查 |

简单问答、小查小改不需要组队。Reviewer 只用于高风险、跨模块、安全/数据/权限或用户点名的稳定产物。

小队是显式启用的可选增强：没有 `wf-agent-team`、Codex Host、PI、WorkBuddy 或其他 Harness 时，
业务工作流仍由当前单 Agent、单模型完整运行；未点名或未批准计划时不派遣。

## 安装

### 1. 安装工作流

```text
https://github.com/hayou2002/wf-agent-team
```

或使用 Skills CLI：

```bash
npx skills add hayou2002/wf-agent-team
```

### 2. 准备当前 Agent 原生角色

当前 Codex 默认使用 `agents/` 中的五个 `wf-*` TOML 角色，安装到 Codex 个人角色目录，
并把 `references/setup.md` 中的并发上限设为 3。模型与思考档由 Magpie 配置，执行不离开 Codex。
正常派遣不跑完整预检；角色缺失、配置异常或用户要求检查时运行：

```powershell
py -3 scripts/preflight.py magpie
```

脚本只返回简短结果和完整模型标识；模型按最后一个 `/` 后的完整名称匹配，保留必要前缀。
### 3. 开始使用

输入：

```text
用 wf-agent-team 完成这个任务，默认在当前 Agent 中分工。先告诉我角色、模型、派遣与并行上限、约定返工和停止条件，等我确认完整计划后再开启。
```

一次确认覆盖计划内探索、执行、设计、审查和约定返工；扩大范围、增加轮次或使用计划外资源才重新确认。
只确认需求、设计稿或施工单不等于允许派遣。

## 使用边界

- 子 Agent 不继续派 Agent，同时活动最多 3 个。
- 不使用外部 Harness；Explorer/Reviewer 的只读靠角色提示和派后 diff 检查。
- 写入任务必须有明确文件归属，并行任务不能共享写入范围。
- 设计者只交设计契约或明确授权的静态设计稿；真实产品实现必须由执行者接手。
- 越界产物标为未验收，停止并隔离对应改动，不做事后追认。
- 发布、部署、删除数据、线上配置与付费动作仍按原业务工作流确认。
- 同一任务最多两轮返工，仍无进展就停止并报告，必要时再提议专家会诊。
- 阶段变化或重要结果时合并汇报：整体进展、子任务摘要、下一步和用户待办；不等全部结束，也不逐条刷屏。
- 长期项目使用 `scripts/team_tools.py init-project <项目目录>` 创建计划、任务、进度、决策和审查模板，不覆盖已有档案。
- 个人队伍可保存到 `references/habits/teams.local.json`；该文件不进 Git。仓库内的示例格式不覆盖个人配置。

## 仓库内容

- `SKILL.md`：触发、授权、后端选择、角色选择与调度硬规则。
- `references/backends.md`、`references/kimi-mcp.md`：历史外部调度资料，不属于当前执行路径。
- `references/roles.md`：角色职责提示。
- `references/playbook.md`：标准、完整、专项小队的执行细节。
- `references/habits.md`：个人模型偏好与成本约束。
- `references/setup.md`：原生角色安装、权限与恢复说明。
- `references/sops/vibecode.md`：VibeCode 的显式接入、单 Agent 默认、计划授权与进度模板。
- `references/sops/handoff.md`：长任务阈值、强制收尾、交接模板和新 Thread 启动方式。
- `references/model-evidence.md`、`references/teams.example.json`：模型研究资料与格式示例，不改变固定队伍。
- `references/project-management.md`：项目档案、派遣契约、逐片审查与效率监控。
- `references/communication.md`：中文分析、开工整组预告、阶段报告与异常沟通。
- `scripts/agent_dashboard.py`、`assets/agent-dashboard.html`：可选独立看板，仅在用户明确要求时启用，默认不使用。
- `scripts/`：Codex Host / Magpie 轻量检查、交接校验与 Magpie 思考档修复。
- `agents/`：当前 Codex 原生 `wf-*` 角色的 TOML 配置，由 Magpie 管理模型与思考档。
- `sources.json`：专项技能引用与工作流元数据。

## 验证

2026-11-22：结构校验、依赖检查与两条静态预检通过。Codex Host 的 DSH `wf-explorer`
最小只读派遣实测通过，返回的有效配置为 `magpie/api/deepseek-v4.1-flash` + `low`，
并正确读取本次工作流契约。Magpie 当前仅静态检查通过；本次当前 Codex 桌面会话仍把原生
任务体封装为 V2 密文，因此不把 Magpie 运行测试记为通过。

## License

[MIT](LICENSE)

## 同系列

- [wf-vibecode](https://github.com/hayou2002/wf-vibecode)：日常 Vibe Coding
- [wf-design](https://github.com/hayou2002/wf-design)：网页、界面、交互与视觉设计
- [wf-maker](https://github.com/hayou2002/wf-maker)：把流程做成工作流 Skill
