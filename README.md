# AIGameLab：AI 创业小镇

一个用于探索“玩家与 AI 共同创造规则和剧情”的开放式像素游戏实验。开发者提供创业团队的初始场景，玩家通过自然语言与 NPC 交流；承诺、任务、团队规则、NPC 自主行动和延迟后果会持续改变公司与人物关系。

![游戏界面](docs/images/gameplay.png)

## 当前能力

- 玩家与张三、李四、王五进行流式 AI 对话
- 持久化对话记忆、关系和 Token 用量
- 对话驱动 NPC 寻人、移动和 NPC 之间的 AI 协作对话
- 对话产生策略、承诺、任务和团队规则
- 事件日志、因果链、延迟后果和游戏日推进
- 公司资金、用户、收入、产品进度和团队状态模拟
- NPC 独立目标、精力、压力、工作量、承诺、观察和私有信念
- 每天按紧迫度调度一名 NPC 进行受约束的自主决策
- 公司、任务、团队、时间线、设置和 Token HUD
- 玩家可在游戏内配置 OpenAI 兼容的大模型接口

LLM 只负责理解、对话和在合法动作中做选择。世界数值由确定性规则和事件 Reducer 更新，模型不能直接修改资金或宣布任务完成。

## 项目结构

```text
AIGameLab/
├── backend/                         FastAPI、Agent、记忆与世界模拟
├── game/                            Godot 4 游戏工程
├── docs/                            实现方案与项目图片
├── scripts/                         安装和启动脚本
├── THIRD_PARTY_ASSETS.md            素材来源与授权注意事项
└── LICENSE                          CC BY-NC-SA 4.0
```

## 环境要求

- Python 3.10 或更高版本
- Godot 4.5 或更高版本
- 一个 OpenAI 兼容的聊天模型 API；不配置时可以进入游戏，但 AI 对话不可用

## 快速开始

在 PowerShell 中执行：

```powershell
git clone git@github.com:yydCode/AIGameLab.git
cd AIGameLab
.\scripts\setup.ps1
```

编辑 `backend/.env`，至少填写：

```dotenv
LLM_MODEL_ID=deepseek-chat
LLM_API_KEY=your-api-key
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_THINKING_ENABLED=false
```

启动后端：

```powershell
.\scripts\start_backend.ps1
```

后端地址为 `http://127.0.0.1:8001`，接口文档位于 `http://127.0.0.1:8001/docs`。

另开一个 PowerShell 窗口启动游戏：

```powershell
.\scripts\start_game.ps1
```

也可以直接用 Godot 编辑器打开 `game/project.godot`。

## 操作

- `WASD` 或方向键：移动
- `E`：与附近 NPC 交谈
- `Enter`：发送对话
- HUD 的“下一天”：推进公司模拟并在后台触发一次 NPC 自主决策

## 测试

```powershell
.\.venv\Scripts\python.exe -m pytest -q backend
```

当前测试覆盖记忆隔离、任务与承诺、规则投票、幂等回调、NPC 行动、14 天自主模拟和 30 天纯规则模拟。

## 数据与安全

运行数据保存在 `backend/memory_data/`，该目录不会提交。`backend/.env` 和游戏内保存的 API Key 同样被 Git 忽略。提交前请运行：

```powershell
git status --short
```

不要提交真实 API Key、数据库、日志、虚拟环境或 Godot 安装包。

## 设计文档

- [开放世界因果叙事实现方案](docs/OPEN_WORLD_IMPLEMENTATION_PLAN.md)
- [第三方素材说明](THIRD_PARTY_ASSETS.md)

## 来源与许可证

本项目由《Hello-Agents》V1.0.3 第 15 章配套案例继续开发而来，遵循上游项目的 [CC BY-NC-SA 4.0](LICENSE)：使用时需要署名，仅限非商业用途，并以相同许可证共享衍生作品。
