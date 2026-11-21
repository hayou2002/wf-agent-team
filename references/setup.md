# Codex 原生小队 · 安装与恢复

本工作流明确依赖 Codex 原生子 Agent，不是跨宿主通用技能。

## 已安装内容

- 全局角色目录中的 `Explorer.toml`、`Executor.toml`、`Designer.toml`、`Reviewer.toml`、`ExpertAdvisor.toml`。
- 全局配置将同时活动的子 Agent 限制为 3 个：`[agents]` 下的 `max_concurrent_threads_per_session = 3`。
- 五个业务工作流已增加按需入口；全局路由已指向真实技能目录。
- `default-sentinel.toml.example` 只是可选模板，未安装为默认角色。

## 权限事实

- 子 Agent 继承主会话的沙箱、审批、服务提供方和工具权限。
- 角色文件不能单独把主会话改成只读；Explorer 和 Reviewer 的只读来自角色指令与任务契约。
- 角色文件中的固定模型与思考档优先于临时派发值；ExpertAdvisor 不固定这两项。
- 新增或修改角色后需要新建任务或重启 Codex；当前任务的角色表不会可靠地热更新。

## 恢复

1. 按 `environment.md` 恢复四个专项技能。
2. 按 `habits.md` 的模型表恢复五个角色 TOML；只填写模型标识，不写凭据。
3. 恢复全局并发上限 3，保持可选哨兵未启用。
4. 在新会话核对角色表和实际运行模型；缺角色时停止该路派遣，不用通用角色替代。

## 本次验证

- 2026-11-21：工作流 `check` 与严格 `validate` 均通过，五个业务工作流各登记一个引用。
- 新会话 Explorer 实测：`api/deepseek-v4.1-flash`、`low`，返回 `ROLE_LOAD_OK`。
- 新会话 Reviewer 实测：`api/glm-5.3`、`high`，返回 `GLM_REVIEWER_OK`。
- Executor、Designer、ExpertAdvisor 已完成 TOML 解析与模型目录核对，未做写入或设计实任务。

## 回退本次联动

修改前副本保存在 Magpie 技能工作区的 `backups/20261121-wf-agent-team/`。
回退时先比较当前内容，保留制作期间产生的其他更新，再逐项恢复入口、引用和版本，不整目录覆盖。
