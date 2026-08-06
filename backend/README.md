# 后端

FastAPI 后端负责 AI 对话、持久化记忆、Token 统计、NPC 行动、事件日志和创业公司模拟。

```powershell
cd ..
.\scripts\setup.ps1
.\scripts\start_backend.ps1
```

服务默认监听 `127.0.0.1:8001`。配置说明和完整启动流程见仓库根目录 [README](../README.md)。

核心边界：LLM 只生成对白或结构化候选动作；所有状态变化必须通过校验后的事件和确定性 Reducer。
