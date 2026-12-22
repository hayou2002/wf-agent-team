# wf-agent-team 环境清单

> 由 wf-maker 生成，请勿手改；要改就改 `sources.json` 后重跑 `wf.py env`。

更新时间：2026-12-23

## 开工前自检

第一次用，先跑一次全量探测；以后不用每次扫，真正用到时再按需补：

- 首次使用：`py -3 scripts/check_deps.py --bootstrap`；缺的会提醒，确认后安装（要直接自动装加 `--yes`）。
- 后续使用：不主动全量检查；某个步骤真正用到某依赖却发现没有时，跑 `py -3 scripts/check_deps.py --need 依赖名`。
- 只有 wf-maker 时，把上面的 `check_deps.py` 换成 `wf.py deps <工作流>`。
- 分享给其他人前跑一次 `deps --portable`，确保没有「来源缺失」。
- 依赖级别：`core` 缺失阻塞完整工作流，`conditional` 只在命中路径时阻塞，`optional` 允许降级，`host` 由宿主配置，`private` 不进入公共包。
- 状态要分开确认：已安装、已配置、已验证。文件存在或来源已登记，都不等于真实能力已经就绪。

## 技能依赖

| 技能 | 级别 | 版本 | 关系 | 来源 | 安装方式 | 用途 |
| --- | --- | --- | --- | --- | --- | --- |
| oil-bug-fix | conditional | 0.1.6 / 上游 d911ea9ef26b (2026-12-23) | 引用 | GitHub oil-oil/oil-dev-skills › skills/oil-bug-fix | npx --yes skills add oil-oil/oil-dev-skills --skill oil-bug-fix | 止损：两轮返工无进展后的根因排查与专家会诊 |
| oil-code-review | core | 0.6.0 / 上游 f27d042afea5 (2026-12-23) | 引用 | GitHub oil-oil/oil-dev-skills › skills/oil-code-review | npx --yes skills add oil-oil/oil-dev-skills --skill oil-code-review | 阶段 6：稳定产物的独立代码审查 |
| oil-explore | core | 0.6.0 / 上游 d911ea9ef26b (2026-12-23) | 引用 | GitHub oil-oil/oil-dev-skills › skills/oil-explore | npx --yes skills add oil-oil/oil-dev-skills --skill oil-explore | 阶段 2：大量代码与资料探索的只读规范 |
| oil-plan | core | f27d042afea5 / 本机 0.6.0 / 上游 f27d042afea5 (2026-12-23) | 引用 | GitHub oil-oil/oil-dev-skills › skills/oil-plan | npx --yes skills add oil-oil/oil-dev-skills --skill oil-plan | 复杂开发方案、约束与派单契约，复用已有方案 |

## 自定义配置

第一次用到下面这些技能或工作流时,先问用户一次,再把结果记到对应位置;不改技能文件,不记密钥值。

| 技能 | 需要你定的事 | 记在哪 | 状态 |
| --- | --- | --- | --- |
| (工作流) | 按宿主发现角色、权限、模型与成本 | references/roles.md | 已完成 |

## 凭据与配置

本清单不记录任何密钥值。需要你自行准备的项目：

- 暂无登记；如果用到了需要密钥的步骤，用 `wf.py link <工作流> <技能> --credentials "需要什么、放在哪"` 补上。

## 恢复步骤

1. 先跑自检：`py -3 scripts/check_deps.py`（若存在）或 `wf.py deps <工作流>`。
2. 缺的按上表安装；可自动补装的用 `wf.py deps <工作流> --fix`，逐项确认后执行。
3. 用 `wf.py check <工作流>` 核对每个技能的版本是否和登记时一致。
4. 按「自定义配置」逐项确认；待配置的先问用户，不要替用户选。
5. 凭据按「凭据与配置」一节自行准备，不要写进本目录。
