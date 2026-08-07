# 第三方素材与来源记录

本文件记录当前仓库实际保留的第三方或生成式素材。新增素材必须记录作者、官方来源、许可证全文、本项目修改以及署名要求；来源不明和仅限非商业使用的素材不得进入发行候选。

## Kenney Roguelike Characters 2.0

- 使用文件：`game/assets/open_source/kenney_roguelike_characters/` 下的四张角色图集及原始透明图集
- 作者：Kenney / Kenney Vleugels
- 官方来源：https://kenney.nl/assets/roguelike-characters
- 许可证：Creative Commons Zero 1.0 Universal（CC0 1.0）
- 本地许可证：`game/assets/open_source/kenney_roguelike_characters/LICENSE.txt`
- 修改：本项目组合身体、服装、头发、眼镜、朝向和四帧步行动画，并以最近邻生成 `256x256` 图集
- 复现：`scripts/build_cc0_character_sheets.py`

## Kenney Interface Sounds 1.0

- 使用文件：`game/assets/open_source/kenney_audio/interact.ogg`
- 原文件：`select_006.ogg`
- 作者：Kenney / Kenney Vleugels
- 官方来源：https://kenney.nl/assets/interface-sounds
- 许可证：CC0 1.0
- 本地许可证：`game/assets/open_source/kenney_audio/INTERFACE_SOUNDS_LICENSE.txt`
- 修改：仅重命名

## Kenney RPG Audio 1.0

- 使用文件：`game/assets/open_source/kenney_audio/footstep.ogg`
- 原文件：`footstep03.ogg`
- 作者：Kenney / Kenney Vleugels
- 官方来源：https://kenney.nl/assets/rpg-audio
- 许可证：CC0 1.0
- 本地许可证：`game/assets/open_source/kenney_audio/RPG_AUDIO_LICENSE.txt`
- 修改：仅重命名；运行时应用轻微随机变调

## Local Forecast

- 使用文件：`game/assets/open_source/kenney_audio/local_forecast.mp3`
- 曲名：Local Forecast
- 作者：Kevin MacLeod（incompetech.com）
- 官方来源：https://incompetech.com/music/royalty-free/index.html?isrc=USUAN1300010
- ISRC：USUAN1300010
- 许可证：Creative Commons Attribution 4.0 International（CC BY 4.0）
- 本地许可证：`game/assets/open_source/kenney_audio/CC-BY-4.0.txt`
- 修改：仅重命名
- 必须署名："Local Forecast" Kevin MacLeod (incompetech.com), licensed under CC BY 4.0, https://creativecommons.org/licenses/by/4.0/

## Kenney Roguelike Indoor Pack

- 使用文件：`game/assets/open_source/kenney_roguelike_indoor.png`
- 作者：Kenney / Kenney Vleugels
- 官方来源：https://kenney.nl/assets/roguelike-indoors
- 许可证：CC0 1.0
- 本地许可证：`game/assets/open_source/KENNEY_ROGUELIKE_INDOOR_LICENSE.txt`
- 修改：未修改；当前作为候选家具图块保留

## AI 生成办公室地图

- 使用文件：`game/assets/generated/ai_startup_office_map.png`
- 模型：`gpt-image-2`
- 生成日期：2026-08-06
- 用途：创业公司主场景底图；角色、HUD、标签、动态灯光和碰撞由 Godot 渲染
- 后处理：缩小至 `640x360` 后以最近邻放大为 `1280x720` PNG
- 提示词与复现信息：`game/assets/generated/README.md`
- 发布条件：保留生成记录，并在发行前复核生成账户条款、输入素材权利和 Steam 生成式 AI 披露

## 已移除内容

2026-08-07 已删除原型中的 `game/assets/characters/`、`game/assets/audio/`、`game/assets/interiors/` 和 `game/assets/ui/`。这些文件来源未逐项证明，不得重新进入发行候选。没有本地许可证记录的 `game/addons/godot_mcp/` 开发插件也已从项目配置和仓库工作树移除。
