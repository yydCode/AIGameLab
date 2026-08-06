# 第三方素材说明

`game/assets/` 中的像素角色、室内图块、UI 图片和音频来自本项目所基于的《Hello-Agents》V1.0.3 第 15 章配套案例。上游案例整体声明为 CC BY-NC-SA 4.0，但没有在素材目录中逐项记录原作者、下载地址和单独许可证。

当前仓库因此遵循以下原则：

- 不将这些素材声明为 Apache-2.0 或项目作者原创。
- 保留上游项目署名与 CC BY-NC-SA 4.0 许可证。
- 在公开发行或替换为商业用途素材前，必须逐项核验来源和再分发权限。
- 新增素材时必须在本文件记录作者、来源 URL、许可证和是否修改。

需要核验的素材类别：

- `game/assets/characters/`：像素人物
- `game/assets/interiors/`：办公室和室内图块
- `game/assets/ui/`：UI 图集
- `game/assets/audio/`：背景音乐、交互和脚步音效

来源项目：Datawhale《Hello-Agents》V1.0.3，`code/chapter15/Helloagents-AI-Town`。

## Kenney Roguelike Indoor Pack

- 使用文件：`game/assets/open_source/kenney_roguelike_indoor.png`
- 作者：Kenney Vleugels / Kenney
- 官方来源：https://kenney.nl/assets/roguelike-indoors
- 许可证：Creative Commons Zero 1.0 Universal（CC0 1.0）
- 本地许可证：`game/assets/open_source/KENNEY_ROGUELIKE_INDOOR_LICENSE.txt`
- 修改：未修改原始透明图集；作为后续可交互家具和扩展场景的候选图块保留。

## AI 生成办公室地图

- 使用文件：`game/assets/generated/ai_startup_office_map.png`
- 模型：`gpt-image-2`
- 生成日期：2026-08-06
- 用途：创业公司主场景静态底图；角色、HUD、标签、动态灯光和碰撞由 Godot 独立渲染。
- 后处理：完成治愈像素风格迁移后缩小至 `640x360`，再以最近邻方式放大为游戏使用的 `1280x720` PNG。
- 提示词与复现信息：`game/assets/generated/README.md`
- 授权说明：该素材随本项目按 CC BY-NC-SA 4.0 非商业方式发布；其他用途仍需同时核对图片生成服务条款。
