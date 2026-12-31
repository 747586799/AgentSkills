# 关键词规则卡：kitchen-knife（食物切开 / 刀具）

- 规则 id：`kitchen-knife`
- 触发来源：`specialRule` / `commonRule` / `dragEffect` / `name`
- 触发词：`特殊_食物切碎`、`特殊_切`、`特殊_切割`、`特殊_刀具`，或菜刀/水果刀/切菜刀等「拖拽切开食物」交互描述
- 适用：`kind=item`（刀具端）；被切食物端见 [food.md](food.md)
- 产物摘要：本房间 `KitchenKnifeFeature`（挂刀具物品根节点），可选 `blade` 刀刃区域 `RectTransform`；被切食物在自身预制件内配置 `RawPiece` / `CookedPiece` 状态子节点
- 参考实现：`Assets/Level46/Script/Features/KitchenKnifeFeature.cs`（含可选 `blade` 刀刃区域检测与侧栏过滤）、`Assets/Level43/Script/Features/KitchenKnifeFeature.cs`（挂在 `43_119.prefab`）、`Assets/Level43/Item/43_65.prefab`（含 `Raw`/`Cooked`/`RawPiece`/`CookedPiece`）、公共层 `Assets/Script/NewDecorate/FoodComponent.cs`（`TryCut` / `CutFood` / `StopCutSequence`）

## 触发与 plan 字段

- 当前生成器**不自动挂载** `KitchenKnifeFeature`，命中后把 `kitchen-knife` 加入 `matchedRules`，并按本卡人工挂载配置。
- `audit_check.py` 会检测本房间 `Assets/Level{N}/Script/Features/KitchenKnifeFeature.cs` 是否存在。

## 结构与字段要求

### 1. 刀具端（挂 `KitchenKnifeFeature`）

| 项 | 要求 |
|---|---|
| 挂点 | 刀具物品**根节点**（通过 `DragItemFeatureDispatcher` 接收 `OnHoverCollider` / `OnHoverColliderOut` / `OnBeforeEndDrag` / `OnEndDrag`） |
| 组件 | 本房间 `Level{N}.Features.KitchenKnifeFeature`（禁止引用其他房间脚本） |
| `blade`（可选） | 刀具下的子节点 `RectTransform`（跟随刀旋转/缩放），只用刀刃矩形范围做 `OverlapBoxAll` 检测；留空时沿用整把刀的拖拽悬停碰撞体 |
| 过滤 | 自动忽略 `item.isInMenu`、未在拖拽状态（`!item.drag.isDragging`）、侧栏内食物（`foodItem.isInMenu`）、以及关闭小箱内的目标（公共层 `SmallBoxFeature.IsTargetInsideClosedBox`） |

### 2. 食物端（配套配置，见 `food.md`）

切开功能**不会销毁/替换成另一个预制件**，而是在**同一个食物预制件内**切换状态子节点：

- `Pack` → `RawPiece`（若无 `RawPiece` 则切到 `Raw`）
- `Raw` → `RawPiece`（若切的过程中被加热，会同时显示 `CookedPiece`）
- `Cooked` → `CookedPiece`
- 若 PRD 中完整形态（如 `43_65`）与切开形态（如 `43_66`）是两个编号：完整形态预制件内应同时配置 `RawPiece` / `CookedPiece`（复用切开形态贴图）；切开形态独立预制件仅保留 `Raw` / `Cooked`，不可再切。

## 行为与存档

- 刀具悬停在食物子节点 `foodCollider` 上时调用 `food.TryCut(transform)`，持续悬停达到 `timeToCut1` 后触发 `ExecuteCut` → `CutFood()`。
- 播放 `object_knife_cut_short` 音效、烟雾动画与 `object_new_bling` 音效，并刷新根节点尺寸和 `foodCollider` 大小。
- 刀具本身**不占用存档位**；食物状态由公共层 `FoodComponent` 统一读写（`statuses[1]` 存状态名、`statuses[2]` 存熟度 alpha）。
- 离开目标、松手或禁用时调用 `StopCutSequence()`。

## 组合与冲突

- **禁止把切菜逻辑写进 `DragItem{N}`**；统一走本房间 `KitchenKnifeFeature` + `DragItemFeatureDispatcher`。
- **禁止跨房间引用**：不得直接挂载 `Level43` 的 `KitchenKnifeFeature` 或 `Level36` 的 `CutterComponent` / `RuleComponentUtil`。
- 若刀具本身同时是细长物（`通用_旋转角度03_细长类`），可与 `LongItemFeature` + `HandHoldInfoFeature` 并存，`triggerType` 按细长物规则重算为对调 `Range`。
- 若刀具本身有浮沉属性，按 `flotation.md` 在根节点挂公共层 `DragToolFlotage`。

## 验收点

- [ ] 本房间存在 `Assets/Level{N}/Script/Features/KitchenKnifeFeature.cs` 副本，命名空间为 `Level{N}.Features`，无跨房间引用。
- [ ] `KitchenKnifeFeature` 挂在刀具预制件根节点（不是子节点）。
- [ ] 如配置了 `blade`，确认其矩形覆盖刀刃部位且随刀旋转/缩放。
- [ ] 对应可切食物预制件的 `RawPiece` / `CookedPiece` 子节点及 `foodCollider` 已配置齐全。
- [ ] 侧栏预览与关闭小箱内的食物不会被切开。
