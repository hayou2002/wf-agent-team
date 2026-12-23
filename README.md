# wf-agent-team

<p align="center">
  <img src="./assets/readme/hero.svg" width="100%" alt="wf-agent-team：主 Agent 判断是否委派，按需选择探索、手工、设计或开发能力，最后核验结果">
</p>

按任务需要组织原生子 Agent 协作。主 Agent 先判断委派是否有收益，再交接目标、能力、工具、权限和验收证据，最后核对真实结果。

## 适合什么场景

- 大量只读探索、调用链追踪和资料整理
- 边界清楚的局部实现与测试
- 复杂项目中的视觉、交互、架构或跨层问题
- 需要独立审查、并行调查或跨阶段交接的任务

小事由主 Agent 直接完成。需要协作时只选能补足当前能力的角色。

## 通用角色

| 角色 | 主要职责 | 默认策略 |
| --- | --- | --- |
| `Explorer` | 只读检索、调用链与证据定位 | 缺少事实依据时 |
| `Artisan` | 局部实现、实现审查与回归验证 | 实施范围明确时 |
| `Designer` | 功能取舍、界面与交互评审 | 需要体验判断时 |
| `Programer` | 技术选型、架构与跨层实现 | 需要技术决策时 |

审查与会诊是工作方式。主 Agent 可以自查，也可以请对应专家独立评审或分析难题。需要独立审查时，另开未参与实施的上下文。角色模板不绑定模型、思考档或具体宿主。只有当前宿主真实可见、权限明确的角色才能被派遣。

## 安装

把仓库地址交给你的 Agent，让它安装 `wf-agent-team`：

```text
https://github.com/hayou2002/wf-agent-team
```

也可以使用 Skills CLI：

```bash
npx skills add hayou2002/wf-agent-team
```

首次使用按[环境配方](references/environment.md)和[宿主验收](references/setup.md)验证派单与回收。支持临时子 Agent 的宿主无需安装四份角色模板。

```text
评估这个任务是否适合委派。若适合，选择当前宿主可用的角色，说明分工和验证方式并开始。
```

## 一次协作怎么结束

例如，开发方案已经确认，只缺一项实现，就把方案相关部分和验收用例交给一位执行者。主 Agent 核对差异和用例结果后，回到原开发阶段。需要独立审查时再交给未参与实现的新上下文。

[主流程](SKILL.md)说明何时直接做、何时委派以及如何验收。个人映射见[通用习惯](references/habits.md)。

## 参考资料

- [角色与宿主](references/roles.md)
- [执行手册](references/playbook.md)
- [依赖与证据](references/dependencies.md)
- [宿主适配与恢复](references/setup.md)

## License

[MIT](LICENSE)
