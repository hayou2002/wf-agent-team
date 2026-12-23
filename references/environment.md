# wf-agent-team 公共环境配方

首次运行 `python scripts/check_deps.py --bootstrap`。加 `--full` 检查全部场景并尝试补齐增强项。宿主和工具通过正式入口配置。
用 `--status --json` 查看已安装、已配置、已验证三项结果。用 `--need 名称` 检查对应分支。核心缺失阻塞完整主线，条件依赖只阻塞命中的路径，可选缺失允许降级。
先执行下列最小验证，再用 `--record 名称 --stage verified --fingerprint 验证前指纹 --evidence 本地证据文件` 登记。验证结论由执行者负责。
核心能力在初始化时准备，实际调用看当前步骤。关联工作流独立发版，按各自等级检查，复用有效成果并按约定返回。
latest 优先稳定发布，无正式发布时取默认分支。个人映射、权限结果和验证记录留在本机。

先核对宿主派单、权限和回收入口。按 references/setup.md 运行一次只读任务，核对原始输入后分别记录派单和回收证据。

## 核心专业能力

### dispatch · core · host · latest

- 职责　派发任务
- dispatch 来源与安装　当前宿主的原生协作接口　通过宿主配置
- dispatch 配置与权限　按职责选择实际可用角色，核对允许的工具和范围　只读
- 验证　提交带独立任务标识的只读任务，获得宿主受理记录
- 缺失　主线程处理允许的部分，暂停委派

### collect · core · host · latest

- 职责　回收与核实
- collect 来源与安装　当前宿主的原生协作接口　通过宿主配置
- collect 配置与权限　按职责选择实际可用角色，核对允许的工具和范围　读任务结果和输入
- 验证　按任务标识取回行数及首尾内容，与原文件逐项比对
- 缺失　阻塞依赖该结果的验收，不重复派发写入

## 专项专业能力

### scoped-write · conditional · host · latest

- 职责　受限写入
- 调用时机　需要让子 Agent 修改文件
- scoped-write 来源与安装　当前宿主的原生协作接口　通过宿主配置
- scoped-write 配置与权限　按职责选择实际可用角色，核对允许的工具和范围　只允许新建指定输出文件
- 验证　在临时目录逆序复制样例行，核对输出、原件和目录差异
- 缺失　回退主线程，保留写入受阻说明

### oil-bug-fix · conditional · skill · latest

- 职责　失败止损
- 调用时机　故障复现后需要定位代码根因
- oil-bug-fix 来源与安装　oil-oil/oil-dev-skills / skills/oil-bug-fix　通过宿主安装指定技能
- oil-bug-fix 配置与权限　确认当前执行角色可读取技能并使用所需工具　默认只读，写入另按业务授权
- 验证　复现一个受控缺陷，定位首个异常并给出回归检查
- 缺失　保留复现和排除记录，暂停根因专线

### oil-code-review · conditional · skill · latest

- 职责　独立审查
- 调用时机　业务流程要求独立代码审查
- oil-code-review 来源与安装　oil-oil/oil-dev-skills / skills/oil-code-review　通过宿主安装指定技能
- oil-code-review 配置与权限　确认当前执行角色可读取技能并使用所需工具　默认只读，写入另按业务授权
- 验证　用隔离样例识别已知缺陷，回传位置和失败用例
- 缺失　自查仅供参考，独立审查未完成时不得签收该项

### oil-explore · conditional · skill · latest

- 职责　探索规范
- 调用时机　跨模块开发调查需要追踪调用链
- oil-explore 来源与安装　oil-oil/oil-dev-skills / skills/oil-explore　通过宿主安装指定技能
- oil-explore 配置与权限　确认当前执行角色可读取技能并使用所需工具　默认只读，写入另按业务授权
- 验证　在样例项目返回入口、调用方和测试位置
- 缺失　保留普通只读调查，暂停专项调用链验收

### oil-plan · conditional · skill · latest

- 职责　任务契约
- 调用时机　复杂开发任务缺少已确认的方案
- oil-plan 来源与安装　oil-oil/oil-dev-skills / skills/oil-plan　通过宿主安装指定技能
- oil-plan 配置与权限　确认当前执行角色可读取技能并使用所需工具　默认只读，写入另按业务授权
- 验证　给定样例需求，返回边界、风险和可执行验收条件
- 缺失　沿用已确认方案，否则暂停开发派单

## 可选增强

### oil-delegate · optional · skill · latest

- 职责　仅在用户点名跨 CLI 委派时启用
- oil-delegate 来源与安装　oil-oil/oil-dev-skills / skills/oil-delegate　通过宿主安装指定技能
- oil-delegate 配置与权限　确认宿主可访问入口　按任务最小授权
- 验证　检查目标执行器和授权，按需验证回传
- 缺失　保持原生委派，不冒充外部执行器
