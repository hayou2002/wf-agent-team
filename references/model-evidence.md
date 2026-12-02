# 模型证据与队伍选择

## 先按任务选证据

| 开发任务 | 首选原始来源 | 采集方式 | 不能推断什么 |
| --- | --- | --- | --- |
| 网页、UI 组件、数据可视化、游戏、全栈、移动应用 | [Design Arena 官方 API](https://docs.designarena.ai/api-reference/overview) | 官方 Bearer API；未配置时手工导入 | 不能证明后端正确性、成本或本机可用 |
| 仓库级缺陷修复 | [SWE-bench](https://www.swebench.com/) | 官方榜单/数据；保留 scaffold 与快照 | 不能跨脚手架、pass@k 或推理预算横比 |
| 终端与多步工具任务 | [Terminal-Bench](https://www.tbench.ai/leaderboard) | 官方榜单；记录 harness 与日期 | 不能代表视觉设计或所有业务开发 |
| 工具/函数调用 | [BFCL](https://gorilla.cs.berkeley.edu/leaderboard.html) | 官方仓库与榜单；区分 FC/Prompt 模式 | 不能把不同模式合成一个总分 |

Design Arena 的开发分类包括 `website`、`uicomponent`、`dataviz`、`gamedev`；Agents Arena 另有 `fullstack`、`mobileapps` 等。API 需要单独申请密钥，排名会日内变化，必须保存采集时间。

榜单用于筛选，不直接决定派遣。模型别名、服务商、快照、思考档、Harness 不同就保留为不同上下文；没有同口径证据时标“暂定”。

当前实现只自动接入 Design Arena；SWE-bench、Terminal-Bench、BFCL 先保留官方入口与同口径手工快照，不未经验证就新增网页适配器。每个来源只读取同分类最新快照，原始指标不跨来源相加或平均；各来源分数独立返回，推荐辅助分只取各来源的最高值并明确标注，不把不同榜单当成同一尺度。

## 快照与更新

```powershell
# 需要用户自行在环境变量配置 DESIGN_ARENA_API_KEY，不写入文件
py -3 scripts/team_tools.py collect-design-arena --arena models --category website

# 无 API 时导入官方页面人工核对的 entries；输出明确标为手工快照
py -3 scripts/team_tools.py import --input snapshot.json --source-id design-arena --source-url "https://www.designarena.ai/leaderboard" --category website
```

默认保存到本地 `data/rankings/<来源>/<分类>/<时间>.json`，旧快照不覆盖。此目录不进入 Git；可共享的是采集工具和口径，不是声称实时更新的数据。

## 固定队伍与研究用途

- 当前只使用“原生效率队”：K3.1 Pro 规划，DeepSeek 探索、执行和设计执行，K3 设计，GLM-5.3 审查与疑难会诊。
- 榜单、预算和偏好不参与日常派遣，不自动替换固定模型。
- 只有用户明确要求重新评估搭配时，才使用这些证据和推荐工具；确认新搭配前先修改个人配置。

## 一套骨架，按环节调节

具体 Team 搭配由用户确认后保存到 `references/habits/teams.local.json`。该文件属于个人配置，不进 Git；`references/teams.example.json` 只是格式示例，工具使用它时会明确提示。

队伍配置不把省钱和高质量做成互相矛盾的流程：

`planner` 表示主 Agent 的规划角色；其模型默认跟随当前会话，配置里的模型仅是“如果当前 Harness 支持”的升级建议，不产生一个不存在的外派角色。外派仍使用已有的探索者、执行者、设计者、审查者和顾问映射。

- 检索和普通实现默认可用性价比模型。
- 复杂规划、关键设计和高风险审查按需升级模型或思考档。
- 普通任务可由执行者自验；跨模块、高风险和集成结果交独立审查。
- 项目可以只使用其中一个角色；保存队伍不等于自动派人或同意付费。

本地实际通过情况、失败模式、费用和速度有可靠记录后，作为与榜单并列的证据；不根据单次印象宣布某模型全面最强。
