# 《世家：百年因果》技术方案

> 版本：1.0
> 状态：工程基线实施依据
> 更新日期：2026-07-29
> 目标平台：手机端 PWA，兼容桌面浏览器
> 关联文档：[完整游戏设计方案](./shijia-design-optimized.md) · [手机端 UI 设计与开发方案](./shijia-mobile-ui-design.md)

## 1. 决策摘要

《世家》采用 **Vue 3 + TypeScript + Vite + PWA**。游戏规则、内容、存档和界面严格分层：核心规则是与 Vue 无关的纯 TypeScript；Vue 只负责呈现、导航、草稿和命令协调；全部随机行为由可注入、可保存状态的确定性随机源提供；内容与存档在进入核心系统前必须通过 schema 校验。

首个工程基线使用：

- Vue 3：界面组件与响应式视图。
- Vue Router：四个根页面、详情页和系统返回语义。
- Vite：开发服务器、生产构建和按功能拆包。
- `vite-plugin-pwa` + Workbox：Web App Manifest、应用壳预缓存和显式版本更新。
- Zod：内容、存档、导入数据和环境配置的运行时边界校验。
- `pure-rand`：可重现、可序列化的伪随机序列。
- `@lucide/vue`：通用功能图标。
- Vitest + Vue Test Utils：规则、内容、presenter 和组件测试。
- `fast-check`：状态不变量与命令序列属性测试。
- Playwright + axe：手机视口、主流程、离线、更新和无障碍验证。

首阶段不引入 Pinia、UI 组件框架、CSS-in-JS、虚拟列表、云存档 SDK 或通用 IndexedDB ORM。只有出现经过测量的明确需求，才单独评审依赖。

## 2. 问题与约束

### 2.1 需要解决的问题

1. 手机浏览器和安装后的 PWA 中均可稳定运行。
2. 玩家被来电、锁屏、刷新或系统回收后，已提交历史不能丢失或重复执行。
3. 同一个 seed 和同一组命令必须得到完全一致的游戏状态。
4. 十代历史、人物关系和因果链能够持续增长，但不能让每次渲染遍历全部历史。
5. 内容错误、旧存档不兼容和缓存版本冲突必须显式失败，不能用默认值掩盖。
6. UI 可以快速迭代，同时不能把规则复制到组件中。

### 2.2 非目标

- 本阶段不实现完整十代玩法和正式内容量。
- 本阶段不实现账户、云存档、多人或服务器权威逻辑。
- 本阶段不实现 Roguelike 或 Roguelite 跨局系统。
- 本阶段不封装原生 iOS/Android 客户端。
- 本阶段不为桌面端设计另一套游戏规则。

## 3. 技术基线

### 3.1 运行环境

- 开发环境：Node.js `^22.18.0 || >=24.12.0`，与当前官方 `create-vue` 基线一致。
- 当前验证环境：Node.js `24.15.0`、npm `11.12.1`。
- 包管理器：npm，并提交 `package-lock.json` 保证可重复安装。
- 浏览器目标：当前及前两个主要版本的 Safari、Chrome、Edge；PWA 安装以 iOS Safari 与 Android Chrome 真机为准。

### 3.2 版本策略

- 直接依赖在 `package.json` 使用兼容语义版本，锁文件记录精确解析版本。
- 每次升级 Vue、Vite、Workbox、Zod 或 TypeScript 单独执行完整验证。
- 不自动跨主版本升级。
- PWA 构建版本、内容包版本和存档 schema 版本彼此独立，不用一个版本号代替三个概念。

### 3.3 开源方案选择

| 需求 | 采用 | 不自行实现的原因 |
|---|---|---|
| SPA 构建 | Vite | 官方 Vue 工具链，开发与拆包能力成熟 |
| 页面导航 | Vue Router | 返回栈、可访问导航和路由懒加载已有可靠实现 |
| PWA | `vite-plugin-pwa` + Workbox | Service Worker 生命周期与缓存失效容易出错 |
| schema | Zod | TypeScript 类型不能验证运行时 JSON |
| 随机源 | `pure-rand` | 自写 PRNG 难以审计序列和状态恢复 |
| 图标 | `@lucide/vue` | 保持语义和视觉一致，不重复绘制通用图标；不使用已废弃的 `lucide-vue-next` |
| 属性测试 | `fast-check` | 命令序列和状态不变量需要系统化生成 |
| 浏览器测试 | Playwright | 覆盖 Chromium、WebKit、移动视口与离线场景 |

## 4. 总体架构

```mermaid
flowchart TD
  UI["Vue UI\n页面、组件、草稿"] --> Controller["Application Controller\n命令锁、导航、检查点"]
  Controller --> Engine["Game Engine\nexecute(state, command, context)"]
  Content["Content Registry\nZod 校验与引用索引"] --> Engine
  Random["Deterministic Random\nseed + randomState"] --> Engine
  Engine --> DomainEvents["新 GameState + DomainEvents"]
  DomainEvents --> Presenter["Presenters / Selectors"]
  Presenter --> UI
  DomainEvents --> Save["Persistence Gateway\nIndexedDB + 版本校验"]
  SW["PWA Service Worker\n应用壳与版本更新"] --> UI
```

依赖只能从外向内：

```text
Vue UI -> Application -> Game Core
                |            ^
                v            |
          Persistence      Content
```

`game/core` 禁止导入 Vue、Router、浏览器存储、DOM、Service Worker 或组件代码。

## 5. 目标目录

```text
.
├── docs/
├── public/
│   ├── icons/
│   └── favicon.svg
├── src/
│   ├── main.ts
│   ├── app/
│   │   ├── App.vue
│   │   ├── router.ts
│   │   ├── routes.ts
│   │   └── pwa/
│   ├── game/
│   │   ├── core/
│   │   │   ├── commands/
│   │   │   ├── engine/
│   │   │   ├── model/
│   │   │   └── random/
│   │   ├── content/
│   │   │   ├── schemas/
│   │   │   ├── packs/
│   │   │   └── registry/
│   │   ├── application/
│   │   ├── persistence/
│   │   └── ui/
│   │       ├── components/
│   │       ├── layouts/
│   │       ├── presenters/
│   │       └── screens/
│   └── styles/
│       ├── tokens.css
│       ├── base.css
│       └── shell.css
├── tests/
│   ├── content/
│   └── e2e/
├── index.html
├── vite.config.ts
├── playwright.config.ts
└── package.json
```

不提前创建没有职责和测试的空目录。上面的结构随垂直功能逐步落地。

## 6. 应用启动

启动顺序必须确定：

1. 加载编译时环境配置，并通过 schema 校验。
2. 加载内容包，校验 schema、ID 唯一性和交叉引用。
3. 打开持久化层，读取存档元数据。
4. 校验存档 schema、内容包版本和校验和。
5. 只有全部成功后才挂载可操作的游戏界面。
6. 任一步失败都进入明确的阻断页，显示错误码、影响和可执行动作。

不使用空内容包、默认存档或随机新档掩盖启动错误。

## 7. 游戏核心

### 7.1 命令模型

核心只暴露一个状态转换入口：

```ts
type ExecuteResult = {
  state: GameState;
  events: DomainEvent[];
};

function execute(
  state: Readonly<GameState>,
  command: GameCommand,
  context: EngineContext,
): ExecuteResult;
```

约束：

- 输入状态不可修改，成功后返回新状态。
- 命令携带唯一 `commandId` 和期望状态版本。
- 非法阶段、非法引用、重复命令直接返回结构化错误。
- UI 防抖只改善体验，不能承担幂等正确性。
- 规则层不读取当前时间；需要时间时由 context 注入。

### 7.2 随机性

- 开局记录 `seed`、算法标识和 `randomState`。
- 每次消耗随机数后，将新状态随游戏状态一同提交。
- 内容调度、人物生成和概率结算不得使用 `Math.random()`。
- 测试能够用 seed + 命令历史重放问题。
- 更换随机算法属于存档兼容性变更，必须提供迁移或明确拒绝。

### 7.3 状态与索引

- 实体使用稳定、不透明的 ID，不使用数组位置作为引用。
- 写入时维护人物、关系、因果和史册索引。
- Presenter 只读取公开 selector，不理解底层存储结构。
- 派生显示数据不重复写入 `GameState`。

## 8. 内容系统

内容分为机制数据、本地化文本和媒体清单：

```text
content pack
├── manifest
├── mechanics
├── locales/zh-CN
└── media-manifest
```

构建和启动时必须检查：

- schema 完整性。
- ID 唯一性和引用存在性。
- 事件条件与效果类型是否合法。
- 所有玩家可见字段是否有中文文本。
- 图片、音频引用是否存在。
- 强因果链是否包含来源、中间变化和回响。
- 内容包版本是否与存档声明匹配。

内容错误阻止启动或构建，不跳过错误条目继续运行。

## 9. Vue 应用层

### 9.1 状态边界

1. `GameState`：核心引擎提交后的唯一游戏事实。
2. `DraftState`：未提交的行动分配、选项和文字输入。
3. `NavigationState`：当前路由、任务步骤、弹层和返回位置。
4. `PreferenceState`：字号、动效、声音和语言。
5. `CommandState`：空闲、提交中或失败，任一时刻只能有一种状态。

首阶段不引入 Pinia。应用 controller 用 Vue composable 组合这些边界；当跨页面状态出现明确的生命周期或调试问题时，再评审 Pinia。游戏事实始终由核心状态和持久化层负责，不迁入 Pinia。

### 9.2 路由

根页面保持稳定英文路由和中文显示名称：

| 路由 | 中文入口 | 职责 |
|---|---|---|
| `/house` | 掌家 | 当前任务、资源和家业议事 |
| `/people` | 识人 | 人物、关系、族谱和继承 |
| `/causality` | 追因 | 因果种子、征兆和回响 |
| `/chronicle` | 修史 | 年表、列传、家训与终局 |

工程基线使用 Hash History，保证纯静态部署、刷新和离线导航不依赖服务器重写规则。若正式部署平台支持受控 SPA rewrite，再通过独立架构决策切换 History 模式。

### 9.3 界面职责

- 页面读取 presenter 生成的显示模型。
- 组件只发出结构化玩家意图。
- controller 将意图转换为命令，并负责单次提交锁。
- 命令成功后按“提交新状态 -> 原子存档 -> 展示结果”推进。
- 命令失败保留草稿、当前页码与焦点条目，不伪造成功状态。

## 10. 持久化

### 10.1 存储分工

- IndexedDB：完整存档、命令检查点、内容包元数据。
- `localStorage`：小型非关键偏好，不保存完整历史。
- 内存：未提交草稿和当前页面临时状态。

基线先定义 `PersistenceGateway` 和内存测试实现；正式存档阶段再选择轻量、受维护的 IndexedDB 封装并单独评审，不在尚无数据模型时锁定 ORM。

### 10.2 写入协议

1. 引擎验证并执行命令。
2. 生成递增 `stateVersion` 的完整检查点。
3. 在同一 IndexedDB transaction 中写入新检查点和元数据。
4. transaction 成功后才向 UI 发布“已保存”。
5. 失败时保留旧检查点并显示明确错误。

### 10.3 导入与迁移

- 导入数据先在隔离内存中完整校验，不直接覆盖现存档。
- 迁移只允许显式、单向、逐版本执行。
- 迁移结果再次完整校验后写入新记录，原记录保留到成功。
- 不兼容版本应拒绝导入并允许用户保留原文件。
- 不使用“缺字段补默认值”作为通用迁移策略。

## 11. PWA

### 11.1 安装清单

- `name`：`世家：百年因果`
- `short_name`：`世家`
- `display`：`standalone`
- `orientation`：`portrait-primary`
- 提供 `192x192`、`512x512` 和 maskable PNG 图标。
- 主题色、背景色与启动壳一致，避免启动闪屏换色。

### 11.2 缓存边界

使用 Workbox `generateSW`：

- 预缓存 HTML、JS、CSS、字体、应用图标和基线静态资源。
- 首阶段不缓存遥测、云接口或未知第三方请求。
- 正式事件图片按内容版本使用明确策略，不混入无限增长的通用缓存。
- 清理旧构建缓存，但不触碰 IndexedDB 玩家存档。
- 离线只承诺已经随应用发布或已经完整下载的内容。

### 11.3 更新策略

使用 `registerType: "prompt"`，禁止静默 `autoUpdate`：

1. 检测到新 Service Worker 后显示“新版本已就绪”。
2. 正在提交命令或保存时禁止刷新操作。
3. 完成检查点后，玩家主动确认更新。
4. 刷新前再次确认当前状态已持久化。
5. 新版本启动后先验证内容包和存档兼容性，再进入游戏。

更新失败必须保留当前可运行版本，不能循环刷新。

## 12. 样式与资源

- CSS 自定义属性定义颜色、字体、间距、层级、动效和安全区。
- `tokens.css` 只定义语义令牌；组件禁止散落品牌色十六进制值。
- 使用 `100dvh` 与 `env(safe-area-inset-*)` 处理移动视口。
- 主游戏页面固定在 `100dvh` 内，不产生纵向滚动；人物、因果、史册和长叙事采用显式分页。
- 内容 schema 声明玩家可见文案长度预算，超出预算使内容测试失败，不静默截断。
- 必要触控目标至少 `44x44px`，主命令高度 `56px`。
- 图像按真实显示尺寸提供 AVIF/WebP，并声明宽高与裁切焦点。
- 通用功能图标来自 Lucide；品牌标志和游戏图像使用项目资产。

## 13. 错误模型

错误使用稳定代码而不是依赖显示文案：

```text
BOOT_CONTENT_INVALID
SAVE_SCHEMA_UNSUPPORTED
SAVE_WRITE_FAILED
COMMAND_PHASE_INVALID
COMMAND_DUPLICATED
CONTENT_REFERENCE_MISSING
PWA_UPDATE_FAILED
```

玩家界面说明“发生了什么、影响是什么、下一步能做什么”；诊断详情提供错误码和版本。日志不得包含完整存档、玩家自定义姓名或其他敏感内容。

## 14. 质量策略

### 14.1 测试层级

| 层级 | 工具 | 阻断条件 |
|---|---|---|
| Unit | Vitest | 核心命令、selector、presenter 失败 |
| Property | Vitest + fast-check | 状态不变量或确定性失败 |
| Content | Vitest + Zod | schema、引用、翻译或媒体缺失 |
| Component | Vue Test Utils | 语义、禁用、焦点或命令锁失败 |
| E2E | Playwright | 启动、导航、离线、更新或恢复失败 |
| Accessibility | axe + 人工辅助技术 | 严重问题或主流程不可达 |

### 14.2 固定验证命令

```bash
npm run format:check
npm run check
npm run lint
npm run test:unit
npm run test:content
npm run test:e2e
npm run build
```

文档、配置或纯核心改动可以先运行相关最小集合，但交付工程基线时执行完整链路。

### 14.3 基线验收

- 新环境执行 `npm ci` 后可启动和构建。
- 四个根页面在 `320x568`、`390x844`、`430x932`、`667x375` 无横向溢出或纵向滚动。
- 文档根、应用壳、主舞台和当前根页面满足 `scrollHeight === clientHeight`。
- 应用可安装，离线刷新仍能进入应用壳。
- 新版本只能经玩家确认刷新。
- `game/core` 不依赖 Vue 或浏览器 API。
- 内容边界错误会让测试和启动明确失败。
- Unit、Content、E2E 和生产构建全部通过。

## 15. 性能预算

中端 Android、4G、冷启动目标：

| 指标 | 目标 | 发布警戒线 |
|---|---:|---:|
| LCP | `<= 2.5s` | `> 3.5s` |
| INP | `<= 200ms` | `> 300ms` |
| CLS | `<= 0.05` | `> 0.1` |
| 本地命令反馈 | `<= 100ms` | `> 200ms` |
| 首屏关键 JS gzip | `<= 120KB` | `> 160KB` |
| 首屏关键 CSS gzip | `<= 30KB` | `> 40KB` |

大型史册、关系局部图、导入导出和非当前内容按路由或功能动态加载。只有分析报告证明存在瓶颈时才增加 memoization 或虚拟列表。

## 16. 实施顺序

### 阶段 A：工程基线

- Vue、Vite、Router、PWA、TypeScript 和测试配置。
- 移动端应用壳、四个根入口、错误边界和更新提示。
- 最小纯核心命令示例与内容校验示例。
- 完整质量命令可运行。

### 阶段 B：三代垂直切片

- 家族创建、行动分配、普通事件、结果和回合结算。
- 人物、继承和一条三段式因果链。
- IndexedDB 检查点、恢复、导入与导出。
- 固定 seed 回归和目标玩家原型测试。

### 阶段 C：内容扩展

- 时代转换、家训、分家、关系与史册。
- 内容生产工具、覆盖矩阵和批量模拟。
- 正式媒体资源的版本化加载。

### 阶段 D：发布质量

- 十代压力测试、存档迁移、性能与真机矩阵。
- PWA 更新演练、离线边界和发布回滚。
- VoiceOver、TalkBack 与目标玩家验收。

## 17. 高风险点与决策门

| 风险 | 最早检查 | 决策门 |
|---|---|---|
| PWA 更新与存档版本冲突 | 工程基线 | 更新前检查点与兼容性 E2E 通过 |
| Vue 状态侵入核心规则 | 首个命令 | 纯 Node 环境可执行核心测试 |
| 内容错误被静默跳过 | 首个内容包 | 非法引用阻断构建与启动 |
| 手机返回导致重复命令 | 首个任务流 | 双击、返回、刷新 E2E 均只提交一次 |
| 十代数据导致渲染退化 | 三代切片 | selector 与索引基准达标后再扩量 |
| 设计文档超前声称已验证 | 每个阶段 | 只有真实测试证据才能提高证据等级 |

## 18. 尚待人工确认

1. 正式部署平台、域名和基础路径。
2. PWA 图标、启动色和商店展示资产。
3. IndexedDB 封装库是否在存档模型稳定后引入。
4. 是否需要遥测；如需要，必须先定义数据最小化和同意流程。
5. 三代垂直切片通过后，是否再评审 Pinia、Vue I18n 或原生封装。

## 19. 官方依据

- [Vue：Quick Start](https://vuejs.org/guide/quick-start.html)
- [Vue Router：Guide](https://router.vuejs.org/guide/)
- [Vite：Getting Started](https://vite.dev/guide/)
- [Vitest：Guide](https://vitest.dev/guide/)
- [Vite PWA：Guide](https://vite-pwa-org.netlify.app/guide/)
- [Vite PWA：Prompt for update](https://vite-pwa-org.netlify.app/guide/prompt-for-update.html)
- [Workbox：GenerateSW](https://developer.chrome.com/docs/workbox/modules/workbox-build#generatesw)
- [Playwright：Test](https://playwright.dev/docs/intro)
- [MDN：Service Worker API](https://developer.mozilla.org/en-US/docs/Web/API/Service_Worker_API)
- [MDN：IndexedDB API](https://developer.mozilla.org/en-US/docs/Web/API/IndexedDB_API)

---

本方案是工程实现和验证的约束，不是已完成能力清单。任何标为目标的能力，都必须由代码、自动化测试、真机记录或玩家实验提供证据后才能改为“已实现”。
