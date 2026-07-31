# V1 垂直切片运行手册

> 当前状态：V1 已完成，Godot 4.7.1 下通过完整自动回归与窗口渲染验收。

## 启动

```bash
cd /Volumes/Apple/work/code/game/renshengmoni
/Users/dyan/Downloads/Godot.app/Contents/MacOS/Godot --path .
```

默认入口为 `res://scenes/world/world.tscn`。方向键、WASD、手柄左摇杆或十字键移动；靠近居民、修复点或生态园时按 Enter / 手柄确认键互动。进入生态园后按 Q 或手柄 B / 圆键返回小镇。

## 生成像素资产

V1 PNG 由可复现生成器创建，输出可以直接用 Pixelorama 打开并精修：

```bash
/Users/dyan/Downloads/Godot.app/Contents/MacOS/Godot \
  --headless --path . --script res://tools/generate_v1_assets.gd
```

当前规格为 16 px 原始像素、3 倍最近邻放大，最终 tile 为 48 x 48。玩家帧为 48 x 72。生成器会写入 `assets/v1/`，Godot 使用 nearest filter、viewport stretch、keep aspect 和 integer scale，禁止非整数像素扭曲。

## 自动验证

```bash
GODOT_BIN=/Users/dyan/Downloads/Godot.app/Contents/MacOS/Godot \
  ./scripts/run_v1_smoke.sh
```

脚本先运行全部 M0 回归，再验证完整世界进度、v3 联合存档、v1/v2 迁移、540 个地图格、六个交互点、12 种植物、3 名居民、2 种动物、Dialogue Manager 项目对话资源及资源释放。成功时最后输出 `V1 world slice smoke passed`。

## 完整游玩路径

1. 在小镇西侧与阿禾交谈。
2. 进入生态园，在东北休息角种下带 `aroma` 特征的植物，按 `E` 结算一天。
3. 移动到生态园风铃标记处，按 `R` 修复第一处公共空间，按 `Q` 返回小镇。
4. 在池塘边与溪木交谈。
5. 回生态园种下至少 3 种不同的喜水植物：苔藓、芦苇、蕨类、莎草均可。
6. 返回小镇检查旧栈桥。修复后小镇进入晚秋，萤火虫回到湿地。
7. 与种子亭旁的小满交谈，完成 V1。

小镇与生态园会自动保存同一份 v3 存档；`K` 可手动保存，`L` 可读取，生态园按 `Q` 返回小镇。

## V1 验收范围

- 12 种植物、2 种动物、3 名居民。
- 风铃角与湿地栈桥两处可见修复。
- 初秋到晚秋的一次世界色板、物件、动物与对话变化。
- “生态布置 → 居民回应 → 公共空间修复 → 生物回归 → 情感收束”的完整因果链。
- 农场与世界进度统一保存，非法前置状态拒绝载入。

## 固定依赖

- Godot `4.7.1.stable.official.a13da4feb`
- Dialogue Manager `3.10.5`，MIT，位于 `addons/dialogue_manager/`
- Pixelorama `1.2`，MIT，仅作为外部美术工具，不进入运行时依赖

2026-07-30 已验证 960 x 540 的初秋与晚秋窗口状态、1920 x 1080 全屏整数缩放和 1024 x 768 的 4:3 letterbox。当前机器尚未连接实体手柄，映射已配置但仍需设备实测。
