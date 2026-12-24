# 关键词规则卡：click-spawn（单击生成物品，源物品保留）

- 规则 id：`click-spawn`
- 触发来源：`click`
- 触发句式：含 **「单击生成奶油」**、**「单击可生成新物品【抽纸】」** 等类似描述（源物品保留，可重复/无限次生成）。
- 适用：`kind=item`
- 产物摘要：透明 `btn1`、本房间 `ClickSpawnFeature`、plan 的 `clickSpawnItemId`
- 实现参考 Level35 `PaperDispenserFeature`（`35_2040.prefab` 生成 `35_3075.prefab`）。

## 前提（硬约束）

产出物品的 PRD id **必须由用户指出**；用户未给出时必须先使用 AskUserQuestion/对话询问，禁止按名称猜测、不得留空直接生成。确认后写入 `clickSpawnItemId`（如 `126`、`123`）。

## plan 字段

| 字段 | 要求 |
|---|---|
| `clickSpawnItemId` | 产出物品 PRD id（如 `126`、`123`），用户确认后填写；生成器解析为房间物品包内资源名 `{N}_{id}` |

## 生成器自动部分（`EnsureClickSpawn`）

读 plan 的 `clickSpawnItemId`，非空时补透明 `btn1`、挂本房间 `ClickSpawnFeature` 并回填字段；字段为空但 click 命中时只告警提示先向用户确认 id。

| 项 | 要求 |
|---|---|
| 组件 | `ClickSpawnFeature`（`Assets/Level{N}/Script/Features/ClickSpawnFeature.cs`，命名空间 `Level{N}.Features`）挂物品根节点；缺文件时告警跳过，需从 Level35 `PaperDispenserFeature` 复制并改命名空间，**不要放公共层** |
| `spawnButton` | 透明 `btn1` 的 `Button`，尺寸位置对齐 `icon` |
| `spawnItemId` | 产出物品在房间物品包内的资源名 `{N}_{id}`（由 `clickSpawnItemId` 解析） |
| `spawnLocalPosition` | 相对源物品根节点的生成位置，生成器占位 `(0, icon 高 × 0.3, 0)`，需按美术微调 |
| `registerOnSpawn` / `disableNestedItemPhysics` | 生成后是否登记房间物品列表 / 是否禁用生成物子物品物理；默认 `true` / `false` |
| `spawnSound` | 生成音效，默认 `object_new_bling` |
| `spawnEffect` | 可选源物品即时生成特效；支持子节点或粒子预制体（兼容 `UIParticle`、`Particle2DUGUI`、`ParticleSystem`）。若已配置 `newItemEffect` 且不希望源物品重复播同一粒子，可置空（如 `44_122`、`44_70`） |
| `newItemEffect` | 可选新物品出现粒子 Transform 或预制体（常用 `Assets/MainApp/Effect/ParticlePrefab/UIPrefabs/ITEM_NewItem.prefab`），挂源物品根节点下、位置/旋转/缩放归零、默认 `active=false`；因源物品需无限复用，运行时**克隆**到新生成 `DragItem` 的局部原点 `(0,0,0)`，由新物品协程延迟播放并在播完后销毁 |
| `newItemEffectDelay` | `newItemEffect` 与 `newItemSound` 的延迟时间（秒），默认 `0.3`；若需随生成立即播放可设为 `0`（如 `44_122`、`44_70`） |
| `newItemSound` | 新物品出现音效，默认**留空**（避免与 `spawnSound` 的 `object_new_bling` 重复播放） |
| 行为 | `OnCSCall` 忽略侧栏、关闭小箱；异步从 `level{N}/level{N}_items.unity3d` 加载 `spawnItemId`，在源物品下按 `spawnLocalPosition` 实例化后挂到 `controller.cont` 交给物理下落，初始化 `data`/控制器/光照/刚体并 `SaveData`；随后克隆 `newItemEffect`（先隐藏）到新物品下并由新物品启动协程延迟播 `newItemSound` + `newItemEffect`（播完销毁）；源物品**保留不删除**；`OnDisable` 作废未完成的异步加载请求；不占存档位 |

## 人工补齐

- `btn1` 范围与 `spawnLocalPosition` 位置按美术微调。
- 产出物品预制件需已生成并在 `level{N}_items.unity3d` 中；不在时生成器告警，需先补齐产出物品。
- 本房间 `ClickSpawnFeature.cs` 副本。

## 组合与冲突

- 与 `unwrap` 互斥：拆袋删除源包装、不可复原；单击生成保留源物品、可重复。
- 若 click 同时出现开关描述与粒子，不要误归到 `click-toggle-effect`；按主要语义选一个主规则并在 `matchedRules` 记录真实命中。
- 同一行若还命中其它 drag/click 规则，按索引全量收集并合并；`btn1` 若已存在则复用（`EnsureToggleButton` 生成器逻辑）。

## 验收点

- [ ] `matchedRules` 含 `click-spawn`；`clickSpawnItemId` 已由用户确认并填写。
- [ ] 根节点有 `btn1` 与 `ClickSpawnFeature`，`spawnItemId`/`spawnButton` 已回填。
- [ ] 若需新物品出现特效，已绑定 `newItemEffect`（如隐藏的 `ITEM_NewItem`）；确认未与 `spawnEffect`/`spawnSound` 重复配置，并按需设置 `newItemEffectDelay`（如 `0` 或 `0.3`）。
- [ ] 产出物品预制件存在。
- [ ] 本房间 Feature 副本存在，无跨房间引用。
- [ ] `spawnLocalPosition`、`btn1` 范围已列入人工待补清单。
