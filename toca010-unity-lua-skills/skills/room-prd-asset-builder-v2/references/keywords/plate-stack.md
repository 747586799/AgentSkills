# 关键词规则卡：plate-stack（特殊_堆叠_盘子）

- 规则 id：`plate-stack`
- 触发来源：`specialRule` 含 `特殊_堆叠_盘子`
- 适用：`kind=item`（如 44_167 盘子）
- 需求语义：盘子可叠放在其他盘子上，盘子上的物品随盘子一起移动。
- 参考实现：`Assets/Level36/Item/36_12.prefab`（空盘）、`36_127.prefab`（装食物的盘子）与 `Assets/Level45/Item/45_90.prefab`（177×63 盘子）。
- 产物摘要：`collider` 叠放基准条、`Collider2DTool{N}`、`DragItem.stackMutexGroup="plate"`。

## 生成器自动部分（`EnsurePlateStack`）

**已由生成器自动处理**：按根节点尺寸生成盘子叠放结构，并在后续 `ApplyDragTrigger` 按默认规则写 `triggerType`（无 Food/Drink/Book/Long/HHI 时 `Point`）。

| 项 | 要求 |
|---|---|
| 根节点 DragItem | `stackMutexGroup = "plate"`；`ColLayers` 需包含 `0,3,4`（从零构建物品基线默认即 `0,3,4`） |
| 子节点 `collider` | 根节点直接子节点、名字固定 `collider`；Layer 取 `ColiiderLayer`（7）；`BoxCollider2D` 覆盖整个盘面（`size ≈ 0.984w × 0.973h`，`offset` 使中心与根节点重合）、`isTrigger=1` |
| `collider` 的 RectTransform | 不是盘面，而是**叠放基准条**：宽 `w+1`、高 `10`、`y ≈ -0.105h`（参考 36_12 的 `261×10 @ y=-9`；45_90 的 `150×10` 为旧参考尺寸）。物品放到盘子上时底边对齐到该条带 `y - 5`，形成每层约 1/3 盘高的错位叠放 |
| `Collider2DTool{N}`（挂 `collider`） | `colLayer = "3"`、`isAdsorption = 1`、`isContainer = 0`、`checkWidth = 1`、`widthLimit = -1`（或按盘口宽）、`heightLimit = -1`、`isPutIn = 0`、`stackMutexGroup = "plate"`、`canHoldItemCount = -1`、`NumLimit = 0` |
| 堆叠互斥 | 由公共层 `DragItem.CanStackOnColliderByMutexGroup` 处理：`Collider2DTool.stackMutexGroup` 与物品 `DragItem.stackMutexGroup` 同为 `plate` 时，同一盘面只允许放一个同组盘子；盘子放上后成为该盘子 `collider` 的子节点，可再在顶盘 `collider` 上继续叠；普通物品（`stackMutexGroup` 为空）可放在空盘面上，但盘面上已有盘子时会被互斥拒绝 |

## 说明与人工补齐

- 参考实现里 36 盘子的 `collider` 是 `isAdsorption=1 + checkWidth=1`（吸附面式），45_90 是 `isContainer=1 + widthLimit=178 + LongItemPlacement`（容器式）；本 skill 统一采用 36 的吸附面写法（与 44 的 `collider_1` 乐谱架子、`Collider2DTool44` 的 `GetPlacementArea` 兼容更好）。只有当品需要按容器方式（例如强制宽度上限、叠放层级按容器 minExposedHeight 计算）时再人工改 `isContainer=1`。
- 装食物的盘子（类似 36_127）如果带 `FoodComponent`，按「物品 triggerType 规则」会自动成为 `Range`；空盘子（44_167）没有 Food/Drink 等组件，保持 `Point` 即可。
- `collider` 的几何已按 root 尺寸比例自动填好；不同盘子口径/盘沿美术差异需进编辑器微调 `BoxCollider2D.size/offset` 与条带 `y`。盘子放在桌面上时若出现“桌子抢走了落点”，参考 `DragItem36.OnEndDragAction` + `TriggerColliderValid` 的 `nestedSurfacesUnderDrop` 做法在房间胶水层补嵌套承载区优先（当前 44 家具 collider 为顶层薄条，通常无需）。

## 组合与冲突

- **`通用_堆叠` + `特殊_堆叠_盘子`（参考 `44_167`）**：物品同时存在这两个规则且无 `通用_收纳` 时，**只需按 `plate-stack` 执行**（`plan.stack=false`、`matchedRules` 仅记 `plate-stack`、不额外生成 `collider_1`），因为 `plate-stack` 的 `collider`（Layer 7、`colLayer=3`、`isAdsorption=1`、`checkWidth=1`、`stackMutexGroup="plate"`）既支持盘子叠放，也支持在空盘面上放置普通物品。
- 若盘子同时有 `FoodComponent`（`通用_吃`/`通用_食物堆叠`），同时命中 `food.md` 与 `plate-stack.md`；`triggerType` 在阶段 5 按最终组件重算为食物 `Range`。
- 硬约束：盘子靠该 collider 互相叠放，盘面上放东西会挂到盘子 collider 下随盘子移动，禁止另外手写一套互斥逻辑。

## 验收点

- [ ] `matchedRules` 含 `plate-stack`；同时有 `通用_堆叠`（无 `通用_收纳`）时不记 `storage-stack`、`plan.stack=false`、无多余 `collider_1`。
- [ ] 根节点 `DragItem.stackMutexGroup="plate"`，`ColLayers` 含 `0,3,4`。
- [ ] 根下有 `collider` 子节点（Layer 7、`BoxCollider2D` 覆盖盘面、isTrigger=1）与 `Collider2DTool{N}`（`colLayer=3`、`isAdsorption=1`、`isContainer=0`、`checkWidth=1`、`stackMutexGroup=plate`）。
- [ ] `collider` RectTransform 为 `w+1 × 10 @ y≈-0.105h` 的基准条。
- [ ] 若同时是食物，`triggerType=Range`；否则 `Point`。
- [ ] 盘面碰撞体/条带 y 已按美术微调（人工项）。
