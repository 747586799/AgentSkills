# 关键词规则卡：unwrap（单击拆袋生成物品，不可复原）

- 规则 id：`unwrap`
- 触发来源：`click`（PRD「单击交互效果」）
- 触发句式：含 **「单击可拆袋掉落袋中物品（新物品生成），无法复原」** 类描述。
- 适用：`kind=item`
- 产物摘要：透明 `btn1`、本房间 `UnwrapFeature`、plan 的 `clickUnwrapItemId` / `clickUnwrapParticle`
- 数据/美术参考 `35_2025` 包装与 `35_2026` 内容物；实现参考 Level35 的 `UnwrapFeature`（`35_2112.prefab`）。

## 前提（硬约束）

产出物品的 PRD id **必须由用户指出**；`click` 命中该句式但用户没有给出产出物品的 PRD 编号时，**必须先使用 AskUserQuestion/对话向用户询问，不得按名称猜测、不得留空直接生成**。得到确认后写入 `clickUnwrapItemId`（如 `127`）。

## plan 字段

| 字段 | 要求 |
|---|---|
| `clickUnwrapItemId` | 产出物品 PRD id（如 `127`），由用户确认后填写；生成器解析为 `Assets/Level{N}/Item/{N}_{id}.prefab` |
| `clickUnwrapParticle` | 可选：拆袋粒子资源名，读 `particle1` 提取 `ITEM_xxx`；无则空串 |

## 生成器自动部分（`EnsureClickUnwrap`）

读 plan 的 `clickUnwrapItemId`，非空时补透明 `btn1`、挂本房间 `UnwrapFeature` 并回填字段；字段为空但 click 命中时只告警提示先向用户确认 id。

| 项 | 要求 |
|---|---|
| 组件 | `UnwrapFeature`（`Assets/Level{N}/Script/Features/UnwrapFeature.cs`，命名空间 `Level{N}.Features`）挂物品根节点；缺文件时生成器只告警跳过，需从 Level35 复制并改命名空间，**不要放公共层** |
| `openButton` | 透明 `btn1` 的 `Button`（`Image alpha=0`、`raycastTarget=1`、`ClickButton.index=预制件名`），尺寸位置对齐 `icon` |
| `contentsTemplate` | 产出物品预制件（由 `clickUnwrapItemId` 解析为 `Assets/Level{N}/Item/{N}_{id}.prefab`）；找不到时告警跳过 |
| `openingEffect` | 可选拆袋粒子 Transform，由 `clickUnwrapParticle` 从 `Assets/MainApp/Effect/ParticlePrefab` 挂为子节点，默认 `active=false`；**位置决定拆袋烟雾生成点**：主路径优先实例化房间 `Menu/Particle/ITEM_OpenBox` 挂到 `controller.cont` 并对齐 `openingEffect.position`（未配置时回退到 `transform.position`）；模板缺失时兜底将 `openingEffect` 保留世界位置重挂到 `contents.transform` 播放（`worldPositionStays = true`）。粒子查找优先带 `UIParticle` 的 UI 版（详见 `drag-effect.md`） |
| `newItemEffect` | 可选新物品出现粒子 Transform（常用 `Assets/MainApp/Effect/ParticlePrefab/UIPrefabs/ITEM_NewItem.prefab`），挂源物品根节点下、位置/旋转/缩放归零、默认 `active=false`；拆开时重挂到 `contents.transform` 局部原点 `(0,0,0)`，由新物品协程延迟播放，播完按最大粒子时长自动销毁 |
| `newItemEffectDelay` | `newItemEffect` 与 `newItemSound` 的延迟时间（秒），默认 `0.3` |
| `openSound` | 默认 `object_package_bag_open` |
| `newItemSound` | 新物品出现音效，默认 `object_new_bling` |
| 行为 | `OnCSCall` 忽略侧栏、关闭小箱和重复点击；`UpdateFinishInfo(Spawn)` → `FeatureUtility.CreateRoomItem` 在原位/原父节点（保留手持）生成新物品 → 播拆袋音效并在 `openingEffect.position` 播拆袋烟雾 → 将 `newItemEffect` 重挂到新物品并清空原引用，由新物品协程延迟播 `newItemSound` + `newItemEffect` → `DeleteItem` + `RemoveUnit` 删除包装并销毁自身；`OnDisable` 在未拆开禁用时停止/清理并隐藏 `newItemEffect`；**不可复原**、不写开关状态 |

## 组合与冲突

- **若源行同时带 `通用_吃`/`通用_食物堆叠`/`通用_拆袋`（如 44_71~74 咖啡袋/咖啡罐、35_2031）**：源物品仍按食物处理：`EnsureFood` 生成 `Pack` 状态节点与 `FoodComponent`（`canEat=1`、`packId=预制件名`、`rawId/cookedId=产出物`），参考 `food.md`；单击拆袋仍由 `UnwrapFeature` 生成内容物并删除包装本体，两者并存。**不要因为 `clickUnwrapItemId` 非空就跳过食物结构。**
- 产出内容物预制件按自己的 `commonRule` 生成食物/饮品等结构；产出物品需已生成并在 `level{N}_items.unity3d` 中，否则先补齐产出物品。
- 与 `click-spawn` 区别：拆袋是**删除源包装、不可复原**；单击生成是源物品保留、可重复生成。两者不混用。

## 人工补齐

- 拆袋按钮范围、粒子位置按美术微调；新物品落位沿用 `FeatureUtility.CreateRoomItem` 的手持/物理规则。
- 本房间 `UnwrapFeature.cs` 副本（从 Level35 复制改命名空间）。

## 验收点

- [ ] `matchedRules` 含 `unwrap`；`clickUnwrapItemId` 已由用户确认并填写。
- [ ] 根节点有 `btn1`（透明 Image + Button + ClickButton.index=预制件名）与 `UnwrapFeature`，`contentsTemplate` 指向存在的产出预制件。
- [ ] `openingEffect` 位置已按视觉期望摆放（`Menu/Particle/ITEM_OpenBox` 会对齐到 `openingEffect.position`）。
- [ ] 若需新物品出现特效，根节点已挂隐藏的 `ITEM_NewItem` 并绑定到 `newItemEffect`（`newItemEffectDelay`、`newItemSound` 按需配置）。
- [ ] 若同行还有 `通用_吃` 等，`matchedRules` 同时含 `food`，且 `FoodComponent` 的 `Pack` 状态存在；未漏配。
- [ ] 产出物品预制件存在，不跨房间引用。
- [ ] `btn1` 范围、粒子位置已列入人工待补清单。
