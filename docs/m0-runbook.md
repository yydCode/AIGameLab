# M0 运行手册

## 本地启动

在仓库根目录执行：

```bash
godot --editor --path .
```

M0 灰盒场景入口为 `res://scenes/main/main.tscn`，当前项目默认入口已经切换到 V1 世界场景。灰盒使用键盘：方向键或 WASD 移动游标，Enter 放置，Esc 移除生命或收起当前格装饰，Tab 切换生命，E 结算下一天，N 打开农场笔记，R 在风铃角修复风铃，D 放置或移动一个装饰物，K 保存，L 读取，Q 返回小镇。

居民请求在每天结算时检查：在右上角标出的 4 x 4 休息角放置至少一种芳香生命，并让区域平均有效日照不超过 1。请求完成后，将游标移到风铃标记 `(10, 1)` 按 R 修复；修复后可在任意空格按 D 放置或移动装饰。

## 无界面 smoke test

```bash
GODOT_BIN=/path/to/Godot ./scripts/run_m0_smoke.sh
```

脚本会执行三个 smoke test，并把 Godot 的 `SCRIPT ERROR` 或 `ERROR:` 输出视为失败；成功时应输出 `M0 ecology smoke passed`、`M0 farm session smoke passed` 和 `M0 persistence smoke passed`。

## GUT 接入后

将 GUT `9.6.1` 放入 `addons/gut/` 后执行：

```bash
godot -d -s --path . addons/gut/gut_cmdln.gd
```

GUT 目录不直接提交浮动分支；应使用已核验的发行版本，并保留许可证文件。

## CI 最小任务

CI 只做以下检查：

1. 使用 Godot `4.7.1-stable` 导入项目。
2. 执行 smoke test。
3. 接入 GUT 后执行无界面单元/集成测试。
4. 生成调试导出作为构建产物，不自动发布。

2026-07-30 已在 Godot `4.7.1.stable.official.a13da4feb` 上验证：项目导入、生态 smoke test、FarmSession smoke test、v2 持久化往返/备份恢复/v1 迁移/未来版本拒绝、编辑器扫描和主场景 headless 启动均通过。仍需在目标设备上人工检查手柄输入、窗口缩放和 25-30 分钟连续游玩。
