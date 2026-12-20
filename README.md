# wf-agent-team

<p align="center">
  <img src="./assets/readme/hero.svg" width="100%" alt="wf-agent-team：主 Agent 按场景自主调度探索、执行、设计、审查与专家角色">
</p>

按当前宿主能力决定谁来做、什么时候能做、哪些结果可以复用。小事直接办，独立任务按需委派。参见[角色与宿主](references/roles.md)和[时间依赖示例](references/dependencies.md)。

## 为什么需要它

- **先算收益，再扩队**：默认直接办理；只有上下文瓶颈或独立工作流出现时才产生委派费用。
- **角色固定，主模型自由**：当前主 Agent 可以切换模型，子角色仍按各自配置执行。
- **流水线有秩序，阶段可裁剪**：直接办理、一次性子 Agent，以及标准/完整/专项三种固定小队覆盖不同任务，不强迫每次走完整套。
- **结果必须验收**：子 Agent 的自报不能替代文件检查、真实测试和主 Agent 的最终判断。

## 历史 Magpie 角色示例

| 角色（Magpie） | 默认模型 | 思考档 | 职责 |
| --- | --- | --- | --- |
| `wf-explorer` | `api/deepseek-v4.1-flash` | low | 大量代码、日志与资料的只读探索 |
| `wf-executor` | `api/deepseek-v4.1-flash` | high | 在明确写入范围内完成实现 |
| `wf-designer` | `api/kimi-k3` | high | 视觉方向与界面设计 |
| `wf-reviewer` | `api/glm-5.3` | high | 独立审查稳定产物，不修改被审内容 |
| `wf-advisor` | 按次选择 | high | 复杂决策、专项问题与止损会诊 |

这些模型只说明当时的配置。以当前宿主可用角色、实际权限和费用为准。

## 五种用法

| 模式 | 流程 |
| --- | --- |
| 直接办理 | 主 Agent 独立完成，不派子 Agent |
| 一次性子 Agent | 只派一个角色做探索、调研、日志分析、独立评审或一条独立切片 |
| 标准小队 | Explore → 主 Agent 定方案 → Execute → 主 Agent 验证 → Review → 验收 |
| 完整小队 | 标准小队在 Review 前加入 Simplify；精简后有改动则重新审查 |
| 专项小队 | 只保留有收益的角色，例如单独设计、资料探索或独立审查 |

固定小队默认只在 T2 多工作流、跨天固定角色交接、或单 Agent 上下文明显失控时升级。简单问答、小查小改、同文件强耦合和严格串行不组队。标准小队默认进行一次 `wf-reviewer`；低风险专项任务可以说明理由后跳过。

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

### 2. 确认角色并开始使用

复用宿主已有角色。`agents/` 是可选示例。普通派单不安装角色、不改配置。可以这样提问：

```text
评估这个任务是否适合小队模式。若适合，直接说明分工和预计轮次并开始；我会随时叫停。
```

委派时简短说明人选与原因，外部角色补充能力边界。

## 使用边界

- 子 Agent 不继续派子 Agent，同时活动最多 3 个。
- 默认不继承聊天历史；返工续接原角色，独立第二意见使用新角色。
- 子 Agent 只拿任务包，不要求读完整对话；主 Agent 保留决策记录、文件归属和验收。
- 写入任务必须有明确文件归属，并行任务不能共享写入范围；同文件强耦合或严格串行不扩队。
- 发布、部署、删除数据、线上配置与付费动作仍按原业务工作流确认。
- 实际权限由宿主控制，不将只读提示词当成独立沙箱。
- 同一任务最多两轮返工，仍无进展就停止并报告，必要时再提议专家会诊。

## 参考

- [怎样用好子 Agent](https://book.oiloil.org/articles/subagent-workflow)
- [为什么不应盲目构建多 Agent 系统](https://book.oiloil.org/articles/dont-build-multi-agents)
- [复杂项目 AI 提效](https://book.oiloil.org/articles/complex-project-ai-efficiency)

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
