# wf-agent-team

<p align="center">
  <img src="./assets/readme/hero.svg" width="100%" alt="wf-agent-team：主 Agent 经用户确认后调度探索、执行、设计、审查与专家角色">
</p>

一套跟随当前会话的小队工作流。主 Agent 是用户当前实际使用的 Agent、会话和模型，
始终负责需求、拆解与验收；默认通过
**codexhost** 把子任务派给外部 Harness，codexhost 不可用时回退到
**Codex 原生 V1 + Magpie 角色**。

## 为什么需要它

- **先确认，再产生费用**：默认直接办理，不为了“团队感”自动增加子 Agent。
- **主工作台跟随当前会话**：任意 Agent/模型都可统筹，方案和验收不外包。
- **调用模型自家的 Agent**：DeepSeek 走 DSH，Kimi 走 Kimi Code，GLM 走 ZCode。
- **结果必须验收**：外部 Agent 的自报不能替代文件检查、真实测试和主 Agent 的最终判断。

## 默认角色映射

| 角色 | Harness | 模型 | 思考档 | 职责 |
| --- | --- | --- | --- | --- |
| `wf-explorer` | `deepseek-harness` | `magpie/api/deepseek-v4.1-flash` | low | 大量代码、日志与资料的只读探索 |
| `wf-executor` | `deepseek-harness` | `magpie/api/deepseek-v4.1-flash` | high | 在明确写入范围内完成实现 |
| `wf-designer` | `kimi-code` | `magpie/api/kimi-k3` | high | 视觉方向与界面设计 |
| `wf-reviewer` | `zcode` | `magpie/api/glm-5.3` | high | 独立审查稳定产物，不修改被审内容 |
| `wf-advisor` | `kimi-code` | `magpie/api/kimi-k3` | max | 按需的复杂决策与止损会诊 |

主工作台跟随当前会话，不出现在角色表里。DSH 当前只有 `deepseek-v4.1-flash`，
因此“DeepSeek V4.1”暂指该模型；Kimi 固定 K3；GLM 固定 GLM-5.3。

## 两条后端

- **codexhost（主用，直接派遣）**：`codexhost delegate start --harness ...` 创建独立 Thread，
  用 `thread wait/read/send/cancel` 收口；支持父 Thread 和 worktree。正常派遣前不做完整预检。
- **Magpie 回退**：codexhost 版本过旧、Host 不可连或目标 Harness 未就绪时，
  回到 Codex 原生 V1 子 Agent + `.codex/agents/wf-*.toml`。

一次任务只走一条后端，不静默混用。完整契约见
`references/backends.md` 与 `references/playbook.md`。

Magpie 回退只使用 `wf-*` 自定义角色，禁止使用 Codex 自带的 `Explorer`、`Executor`、
`Designer`、`Reviewer`、`ExpertAdvisor` 等无前缀角色。

## 三种小队

| 模式 | 流程 |
| --- | --- |
| 标准小队 | Explore → 主 Agent 定方案 → Execute → 主 Agent 验证 → Review → 验收 |
| 完整小队 | 标准小队在 Review 前加入 Simplify；精简后有改动则重新审查 |
| 专项小队 | 只保留有收益的角色，例如单独设计、资料探索或独立审查 |

简单问答、小查小改不需要组队。Reviewer 只用于高风险、跨模块、安全/数据/权限或用户点名的稳定产物。

小队是可选增强：没有 `wf-agent-team`、Codex Host、Magpie 或额外模型时，
业务工作流仍由当前单 Agent、单模型完整运行；用户不批准派遣时主 Agent 直接完成。

## 安装

### 1. 安装工作流

```text
https://github.com/hayou2002/wf-agent-team
```

或使用 Skills CLI：

```bash
npx skills add hayou2002/wf-agent-team
```

### 2. 准备主用后端

安装 codexhost `>= 0.24.0`，确认 `codexhost-delegation` 技能存在。正常派遣直接开始；
需要检查或诊断时运行：

```powershell
py -3 scripts/preflight.py codexhost
py -3 scripts/preflight.py magpie
```

脚本只返回简短结果和完整模型标识；模型按最后一个 `/` 后的完整名称匹配，保留 Magpie 前缀。
三个 Harness 至少需要的角色对应项应为 `ready`。当前实测就绪的是
`deepseek-harness`、`kimi-code`、`zcode`，Claude Code/OpenCode 未安装。

### 3. 准备 Magpie 回退（可选但建议）

把 `agents/` 下的五个 TOML 文件复制到 Codex 的个人角色目录，并把
`references/setup.md` 中的并发上限设为 3。回退角色的模型和思考档仍由 Magpie 管理；
回退时先跑 `scripts/preflight.py magpie`，有思考档漂移才运行
`scripts/ensure_agent_effort.py --apply`。

### 4. 开始使用

输入：

```text
评估这个任务是否适合小队模式。先告诉我分工、后端和预计派遣轮次，等我同意后再开启。
```

每次实际派遣前，主 Agent 都会先给当前批次的任务、收益、分工和进度方案；
用户明确允许这批后才执行。后续批次重新确认，只确认需求或施工单不等于允许派遣。

## 使用边界

- 子 Agent 或外部 Harness 不继续派 Agent，同时活动最多 3 个。
- 外部 Agent 不继承当前对话；任务必须写成自包含的明文任务文件。
- `delegate start` 没有权限模式参数；Explorer/Reviewer 的只读靠提示和派后 diff 检查。
- 写入任务必须有明确文件归属，并行任务不能共享写入范围。
- 发布、部署、删除数据、线上配置与付费动作仍按原业务工作流确认。
- 同一任务最多两轮返工，仍无进展就停止并报告，必要时再提议专家会诊。
- 多个子 Agent 全部结束后统一汇报：各角色结果、整体进展、下一步和用户待办；无待办写“无需操作”。

## 仓库内容

- `SKILL.md`：触发、授权、后端选择、角色选择与调度硬规则。
- `references/backends.md`：codexhost 预检、命令、线程生命周期与回退触发。
- `references/roles.md`：外部 Harness 的角色提示。
- `references/playbook.md`：标准、完整、专项小队的执行细节。
- `references/habits.md`：个人模型偏好与成本约束。
- `references/setup.md`：安装、权限、回退与恢复说明。
- `references/sops/vibecode.md`：VibeCode 的按需接入、单 Agent 降级、逐批授权与进度模板。
- `scripts/`：Codex Host / Magpie 轻量检查与 Magpie 思考档修复。
- `agents/`：Magpie 回退角色的 TOML 配置。
- `sources.json`：专项技能引用与工作流元数据。

## 验证

2026-11-22：结构校验、依赖检查与两条静态预检通过。Codex Host 的 DSH `wf-explorer`
最小只读派遣实测通过，返回的有效配置为 `magpie/api/deepseek-v4.1-flash` + `low`，
并正确读取本次工作流契约。Magpie 当前仅静态检查通过；本次当前 Codex 桌面会话仍把原生
任务体封装为 V2 密文，因此不把 Magpie 运行测试记为通过。

## License

[MIT](LICENSE)
