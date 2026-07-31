# Godot AI + Codex 接入记录

## 当前状态

- Godot：`4.7.1.stable.official.a13da4feb`
- 插件目录：`res://addons/godot_ai/`
- Godot AI 插件版本：`3.0.7`（本次由你手动升级）
- 项目插件状态：已写入 `project.godot` 的 `[editor_plugins]`
- `uv`：`0.7.6`，路径为 `/opt/homebrew/bin/uv`
- 默认 HTTP 端口：`127.0.0.1:8000`
- 默认 WebSocket 端口：`127.0.0.1:9500`

## 启用步骤

1. 关闭当前项目的 Godot 编辑器窗口。
2. 重新打开本项目，确保插件状态为 Enabled。
3. 在 Godot AI Dock 中打开 `Clients`。
4. 选择 `Codex`，点击 `Configure`。
5. 重启 Codex，让它重新加载 MCP 配置。

插件会根据当前版本尝试使用 `uvx` 安装匹配的 `godot-ai` Python 服务。首次启动可能需要下载依赖；若状态长时间停留在启动中，先检查 Godot 输出面板和网络连接。

## 连接验证

```bash
lsof -nP -iTCP:8000 -sTCP:LISTEN
lsof -nP -iTCP:9500 -sTCP:LISTEN
```

预期能看到 Godot AI 服务监听本机回环地址。然后在 Codex 中进行只读验证：

```text
读取当前 Godot 项目的场景树和 project.godot 设置，不修改任何文件。
```

验证通过后，再允许使用场景写入、脚本执行和运行时节点修改工具。

## 安全边界

- 只使用 `127.0.0.1`，不开放局域网访问。
- 不配置自动批准任意脚本执行。
- Godot AI MCP 和现有 Godot CLI smoke test 并行保留。
- 插件升级前记录版本并运行 `scripts/run_m0_smoke.sh`。
- 不把 `~/.codex/config.toml` 中的个人配置提交到仓库。

## 本次接入结果

- Godot 编辑器已重启，Godot AI Dock 显示 `Server connected`。
- Godot AI Dock 的 Codex 客户端显示已配置（`1 / 19 configured`）。
- Codex 全局配置已由 Dock 写入 `~/.codex/config.toml`：
  `[mcp_servers."godot-ai"]`，地址为 `http://127.0.0.1:8000/mcp`。
- `8000`（HTTP）和 `9500`（WebSocket）均已实际监听本机回环地址。
- 已通过 MCP 只读握手和 `editor_state` 调用，读取到项目 `Echo Town`、Godot `4.7.1` 和当前场景 `res://scenes/main/main.tscn`。
- 已运行 `scripts/run_m0_smoke.sh`，生态与农场会话 smoke tests 均通过。

如果 Codex 当前窗口还没有出现 `godot-ai` 工具，重启 Codex 让它重新加载 `~/.codex/config.toml`；不要修改其他 MCP 配置。
