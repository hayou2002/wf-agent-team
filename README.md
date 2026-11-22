# wf-agent-team

<p align="center">
  <img src="./assets/readme/hero.svg" width="100%" alt="wf-agent-team：主 Agent 经用户确认后调度探索、执行、设计、审查与专家角色">
</p>

一套用于 Codex 原生子 Agent 的个人工作流。主 Agent 始终负责需求、拆解与验收；只有委派确有明显收益时才提出分工，并在用户同意后启动小队。

## 为什么需要它

- **先确认，再产生费用**：默认直接办理，不为了“团队感”自动增加子 Agent。
- **角色固定，主模型自由**：当前主 Agent 可以切换模型，子角色仍按各自配置执行。
- **流水线有秩序，阶段可裁剪**：标准、完整、专项三种小队覆盖不同任务，不强迫每次走完整套。
- **结果必须验收**：子 Agent 的自报不能替代文件检查、真实测试和主 Agent 的最终判断。

## 角色配置

| 角色（Magpie） | 默认模型 | 思考档 | 职责 |
| --- | --- | --- | --- |
| `wf-explorer` | `api/deepseek-v4.1-flash` | low | 大量代码、日志与资料的只读探索 |
| `wf-executor` | `api/deepseek-v4.1-flash` | high | 在明确写入范围内完成实现 |
| `wf-designer` | `api/kimi-k3` | high | 视觉方向与界面设计 |
| `wf-reviewer` | `api/glm-5.3` | high | 独立审查稳定产物，不修改被审内容 |
| `wf-advisor` | 按次选择 | high | 复杂决策、专项问题与止损会诊 |

角色统一在 Magpie 资源库 › 子代理中创建，工作流不使用 Codex 自带的同名角色。
思考档只能写在角色 TOML 的 `model_reasoning_effort`，Magpie 保存角色会冲掉它，
派遣前用 `references/setup.md` 里的 `ensure-agent-effort.py --apply` 补回。
这些模型标识来自当前个人配置，换渠道时请同时修改角色与 `references/habits.md`，不要直接照搬模型名。

## 三种小队

| 模式 | 流程 |
| --- | --- |
| 标准小队 | Explore → 主 Agent 定方案 → Execute → 主 Agent 验证 → Review → 验收 |
| 完整小队 | 标准小队在 Review 前加入 Simplify；精简后有改动则重新审查 |
| 专项小队 | 只保留有收益的角色，例如单独设计、资料探索或独立审查 |

简单问答、小查小改不需要组队。标准小队默认进行一次 `wf-reviewer`；低风险专项任务可以说明理由后跳过。

## 安装

### 1. 安装工作流

把下面的仓库地址交给你的 Agent，让它安装 `wf-agent-team`：

```text
https://github.com/hayou2002/wf-agent-team
```

也可以使用 Skills CLI：

```bash
npx skills add hayou2002/wf-agent-team
```

### 2. 安装全局角色

把 `agents/` 下的五个 TOML 文件复制到 Codex 的个人角色目录，并把 `references/setup.md` 中的并发上限设为 3。

角色配置只包含职责、模型与思考档，不包含账号、密钥或渠道配置。模型访问仍沿用当前 Codex 的提供方设置。

### 3. 开始使用

新建一个 Codex 任务，然后输入：

```text
评估这个任务是否适合小队模式。先告诉我分工和预计派遣轮次，等我同意后再开启。
```

如果确认开启，主 Agent 会显示 `👾 已开启小队模式。`，并在每次派遣前说明派谁、做什么。

## 使用边界

- 子 Agent 不继续派子 Agent，同时活动最多 3 个。
- 默认不继承聊天历史；返工续接原角色，独立第二意见使用新角色。
- 写入任务必须有明确文件归属，并行任务不能共享写入范围。
- 发布、部署、删除数据、线上配置与付费动作仍按原业务工作流确认。
- 子 Agent 继承主会话权限；角色指令中的“只读”不是独立沙箱。
- 同一任务最多两轮返工，仍无进展就停止并报告，必要时再提议专家会诊。

## 仓库内容

- `SKILL.md`：触发、授权、角色选择与调度硬规则。
- `references/playbook.md`：标准、完整、专项小队的执行细节。
- `references/habits.md`：个人模型偏好与成本约束。
- `references/setup.md`：安装、权限与恢复说明。
- `agents/`：可选的通用角色配置；个人环境不使用，统一以 Magpie 里的 `wf-*` 角色为准。
- `sources.json`：专项技能引用与工作流元数据。

## 验证

工作流已通过结构校验与依赖检查。`wf-explorer` 和 `wf-reviewer` 已在新会话中按指定模型与思考档完成加载测试；`wf-executor`、`wf-designer`、`wf-advisor` 已完成配置核对。

## License

[MIT](LICENSE)
