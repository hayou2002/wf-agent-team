# wf-agent-team

<p align="center">
  <img src="./assets/readme/hero.svg" width="100%" alt="wf-agent-team：主 Agent 经用户确认后调度探索、执行、设计、审查与专家角色">
</p>

一套用于 Codex 的小队工作流。主 Agent 始终负责需求、拆解与验收；默认通过
**codexhost** 把子任务派给外部 Harness，codexhost 不可用时回退到
**Codex 原生 V1 + Magpie 角色**。

## 为什么需要它

- **先确认，再产生费用**：默认直接办理，不为了“团队感”自动增加子 Agent。
- **主工作台只用 Codex**：统筹、方案和验收不外包；外部 Harness 只做边界明确的子任务。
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

主工作台始终是 Codex，不出现在角色表里。DSH 当前只有 `deepseek-v4.1-flash`，
因此“DeepSeek V4.1”暂指该模型；Kimi 固定 K3；GLM 固定 GLM-5.3。

## 两条后端

- **codexhost（主用）**：`codexhost delegate start --harness ...` 创建独立 Thread，
  用 `thread wait/read/send/cancel` 收口；支持父 Thread 和 worktree。
- **Magpie 回退**：codexhost 版本过旧、Host 不可连或目标 Harness 未就绪时，
  回到 Codex 原生 V1 子 Agent + `.codex/agents/wf-*.toml`。

一次任务只走一条后端，不静默混用。完整契约见
`references/backends.md` 与 `references/playbook.md`。

## 三种小队

| 模式 | 流程 |
| --- | --- |
| 标准小队 | Explore → 主 Agent 定方案 → Execute → 主 Agent 验证 → Review → 验收 |
| 完整小队 | 标准小队在 Review 前加入 Simplify；精简后有改动则重新审查 |
| 专项小队 | 只保留有收益的角色，例如单独设计、资料探索或独立审查 |

简单问答、小查小改不需要组队。标准小队默认进行一次 `wf-reviewer`；低风险专项任务可以说明理由后跳过。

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

安装 codexhost `>= 0.24.0`，确认 `codexhost-delegation` 技能存在，并检查：

```powershell
codexhost --version
codexhost host info --format text
codexhost harness inspect deepseek-harness --format compact
codexhost harness inspect kimi-code --format compact
codexhost harness inspect zcode --format compact
```

三个 Harness 至少需要的角色对应项应为 `ready`。当前实测就绪的是
`deepseek-harness`、`kimi-code`、`zcode`，Claude Code/OpenCode 未安装。

### 3. 准备 Magpie 回退（可选但建议）

把 `agents/` 下的五个 TOML 文件复制到 Codex 的个人角色目录，并把
`references/setup.md` 中的并发上限设为 3。回退角色的模型和思考档仍由 Magpie 管理；
每次回退启用前运行一次 `ensure-agent-effort.py --apply`。

### 4. 开始使用

输入：

```text
评估这个任务是否适合小队模式。先告诉我分工、后端和预计派遣轮次，等我同意后再开启。
```

如果确认开启，主 Agent 会显示 `👾 已开启小队模式。`，并在每次派遣前说明派谁、用什么后端、做什么。

## 使用边界

- 子 Agent 或外部 Harness 不继续派 Agent，同时活动最多 3 个。
- 外部 Agent 不继承当前对话；任务必须写成自包含的明文任务文件。
- `delegate start` 没有权限模式参数；Explorer/Reviewer 的只读靠提示和派后 diff 检查。
- 写入任务必须有明确文件归属，并行任务不能共享写入范围。
- 发布、部署、删除数据、线上配置与付费动作仍按原业务工作流确认。
- 同一任务最多两轮返工，仍无进展就停止并报告，必要时再提议专家会诊。

## 仓库内容

- `SKILL.md`：触发、授权、后端选择、角色选择与调度硬规则。
- `references/backends.md`：codexhost 预检、命令、线程生命周期与回退触发。
- `references/roles.md`：外部 Harness 的角色提示。
- `references/playbook.md`：标准、完整、专项小队的执行细节。
- `references/habits.md`：个人模型偏好与成本约束。
- `references/setup.md`：安装、权限、回退与恢复说明。
- `agents/`：Magpie 回退角色的 TOML 配置。
- `sources.json`：专项技能引用与工作流元数据。

## 验证

工作流已通过结构校验与依赖检查。`wf-explorer` 和 `wf-reviewer` 已在 Magpie 回退路径中
按指定模型与思考档完成加载测试；codexhost `0.24.0` 的派遣、等待、读取、追问和取消命令
已核对；DSH explorer 的最小只读派遣已完成，目标文件哈希前后一致，项目目录无新增修改。

## License

[MIT](LICENSE)
