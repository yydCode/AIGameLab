# 商业合规矩阵

> 状态：进行中，当前仓库尚不可作为收费构建发布  
> 更新：2026-08-07  
> 说明：这是工程审计记录，不替代律师意见。

## 1. 当前结论

`hello-agents` 运行时依赖、类型和提示词已从后端移除，模型访问改为本项目自有的 OpenAI-compatible Gateway。来源不明的角色、音频、室内和 UI 素材已替换或删除，无本地许可证的开发插件也已移除。根许可证已更换为项目自有内容的专有商业许可证；当前硬阻塞是其余上游衍生代码的逐文件独立重写证据和最终权利审核。关闭这些阻塞前不得把仓库改称“已可商业发行”。

## 2. 代码与提示词

| 范围 | 当前来源/许可 | 状态 | 商业版处理 |
| --- | --- | --- | --- |
| `backend/llm_gateway.py` | 本项目独立实现 | 通过 | 保留；测试超时、熔断、用量和供应商兼容性 |
| `backend/npc_profiles.py` | 本项目新写角色文本 | 通过 | 保留；后续角色改动纳入文本来源记录 |
| `backend/prompt_assembler.py` | 本项目新写提示词 | 通过 | 保留；建立版本号、注入测试和输出评估集 |
| `backend/relationship_manager.py` | 本轮独立重写 | 通过 | 关系数值继续只由规则维护 |
| `backend/batch_generator.py` | 本轮独立重写 | 通过 | 仅作作者编写的环境短句，不冒充模型回复 |
| `hello-agents` 包及类型 | CC BY-NC-SA 4.0 | 已移除 | 门禁禁止重新进入运行时和依赖清单 |
| 其余原型 Python/GDScript/场景 | 基于上游案例继续开发 | 阻塞 | 按行为等价规范逐文件重写并保留作者、日期和评审记录 |
| 第 15 章提示词和角色示例 | 上游案例表达 | 已隔离 | 不复制；书籍只作为架构知识来源 |

## 3. 第三方依赖

| 依赖 | 许可证 | 用途 | 状态 |
| --- | --- | --- | --- |
| Godot Engine 4.x | MIT | 客户端引擎 | 允许，发行时附带声明 |
| FastAPI | MIT | HTTP/WebSocket 服务 | 允许 |
| Uvicorn | BSD-3-Clause | ASGI 运行时 | 允许 |
| Pydantic | MIT | API 数据校验 | 允许 |
| OpenAI Python SDK | Apache-2.0 | OpenAI-compatible 客户端 | 允许，保留 NOTICE 要求审查 |
| HTTPX | BSD-3-Clause | 测试与 HTTP 依赖 | 允许 |
| python-dotenv | BSD-3-Clause | 本地配置 | 允许 |
| pytest | MIT | 测试，不进入发行包 | 允许 |

所有版本在发布时生成锁文件和 SBOM；表中“允许”不代表可以省略许可证文本和 NOTICE。

## 4. 素材

| 路径 | 来源 | 状态 | 处理 |
| --- | --- | --- | --- |
| `game/assets/open_source/kenney_roguelike_indoor.png` | Kenney，CC0 1.0 | 通过 | 可用于商业版，保留本地许可证和来源 URL |
| `game/assets/open_source/kenney_roguelike_characters/` | Kenney，CC0 1.0 | 通过 | 四名角色由本项目生成；保留原图、脚本、许可证和修改记录 |
| `game/assets/open_source/kenney_audio/interact.ogg` | Kenney，CC0 1.0 | 通过 | 路由到 `UI` 总线，保留来源记录 |
| `game/assets/open_source/kenney_audio/footstep.ogg` | Kenney，CC0 1.0 | 通过 | 路由到 `SFX` 总线；基础增益约 -19 dB，运行时轻微随机音量/变调 |
| `game/assets/open_source/kenney_audio/local_forecast.mp3` | Kevin MacLeod，CC BY 4.0 | 通过并需署名 | 路由到 `Music` 总线；发行包和商店资料保留规定署名 |
| `game/assets/generated/ai_startup_office_map.png` | gpt-image-2 生成 | 条件通过 | 保存生成记录；发布前核对账户条款、输入权利和 Steam AI 披露 |
| 原型角色、音频、室内和 UI 目录 | 上游案例，逐项来源不明 | 已移除 | 门禁禁止目录内重新出现源文件 |
| `game/addons/godot_mcp/` | 开发插件，本地无许可证 | 已移除 | 项目不再启用或包含该插件 |

## 5. 许可证状态

- 根 `LICENSE` 已于 2026-08-07 更换为 `yydCode` 专有商业许可证，适用于权利人拥有的当前项目内容。
- 根许可证明确不覆盖第三方素材、依赖、生成式素材、历史提交或权利人并不拥有的内容。
- 第三方资产继续按各自许可证分发；Kevin MacLeod 音乐必须保留 CC BY 4.0 署名。
- 许可证文本变更不等于旧代码已自动取得商业权利；逐文件重写证据和最终权利审核仍是发行门槛。
- 如取得上游权利人的书面商业授权，应把授权范围、版本、地区、平台、期限和再许可条件归档，但不能推定素材作者也已授权。

## 6. 自动门禁

```powershell
python scripts/check_commercial_compliance.py --scope code
python scripts/check_commercial_compliance.py --scope release
```

`code` 当前必须通过，用于阻止受限 Agent 框架重新进入运行时。`release` 在上述许可证和素材阻塞关闭前应当失败；失败是正确结果，不得通过忽略目录或改字符串绕过。
