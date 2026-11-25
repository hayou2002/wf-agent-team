# Kimi Code 的 Magpie MCP 直连

## 适用范围

只在派遣 `kimi-code` 前需要额外检查。其他 Harness 保持“正常派遣不跑完整预检”。

## 已知问题

- Kimi Code 2.6.0–2.7.3 会在 MCP 发现完成前固定会话工具基线，启动较慢的 MCP（尤其是远程 HTTP）工具不会进入模型请求。参见 MoonshotAI/kimi-code #4904、#5294。
- 该回归的修复 #5240 已进入 2.8.0 canary 及之后的 main；2.7.3 及以下不要用于 Magpie MCP。
- Magpie hub 的 `find_tools`/`call_tool` 使用嵌套 `arguments` 对象，部分 Kimi 模型会丢掉参数。搜索改用独立的 stdio `magpie-search`，直接暴露扁平的 `web_search` 工具。

## 固化配置

Kimi Code 使用 2.8.0+（当前使用 canary 时设置用户级环境变量 `KIMI_CODE_UPDATE_CHANNEL=canary`）。

`~/.kimi-code/mcp.json` 需要保留原有 `magpie` hub 和 `magpie-image`，并确认存在：

```json
{
  "mcpServers": {
    "magpie-search": {
      "command": "C:\\path\\to\\magpie.exe",
      "args": ["mcp", "search"]
    }
  }
}
```

`magpie.exe` 的实际路径可以不同。检查脚本会依次使用 `--magpie-exe`、`MAGPIE_EXE`、`%LOCALAPPDATA%\Programs\magpie\magpie.exe` 或 PATH。

## 检查与修复

```powershell
py -3 scripts/ensure_kimi_mcp.py --check
py -3 scripts/ensure_kimi_mcp.py --apply
```

`--check` 只读；`--apply` 只新增或替换 `magpie-search`，写入前生成
`mcp.json.bak-YYYYMMDD-HHMMSS`，不触碰 hub、图片服务器、模型或登录配置。

脚本会同时报告 Kimi 版本和更新通道。版本低于 2.8.0 时，即使配置已存在也会返回失败，
应先升级 Kimi Code。

## 验证

新建 Kimi Code 会话后，确认能看到：

- `mcp__magpie__find_tools`、`mcp__magpie__call_tool`（hub 已恢复）
- `mcp__magpie-search__web_search`（直连搜索）

实际搜索一次，结果应来自 Magpie 的 `web_search`，而不是 Kimi 自带搜索。

## 边界

- 这是 Kimi Code 专属前置检查，不改变其他 Harness 的派遣顺序。
- 不用重新登录 Kimi 来解决 MCP 工具缺失；登录状态与本地 MCP 连接是两件事。
- 不把 `2.7.3` 当作可用基线；升级后如果 `kimi update` 退回稳定版，重新检查版本和通道。
