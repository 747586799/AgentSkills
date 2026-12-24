# 关键词规则卡：multi-item-hook（多物体可选挂钩）

- 规则 id：`multi-item-hook`
- 触发来源：PRD「程序Notes」出现「可挂：……」（列出多个物品编号，如壁架、挂钩架、厨具架可挂炒勺/菜刀/手套/毛巾等），或美术贴图含多个挂钩且允许多种物品任意挂到空挂钩上。
- 适用：接收方家具（挂钩槽位 `hook_1..N`）+ 全部允许挂载的可拖拽物品根节点（如 `46_1058/1059/1060/1064/1065/1066`）。
- 参考实现：Level46 的 `Assets/Level46/Script/Features/HangableItemFeature.cs` + `TowelFoldFeature.cs` + `PlacementTargetFilter.cs` + `PlacementFilterFeature.cs`（另可对照 Level36 `HangableComponent` / `FoldableComponent` 与 Level8 `TowelFeature` / `HangingPinFeature`）。

## 核心设计原则

1. **房间隔离**：挂钩组件与白名单组件必须放在本房间 `Assets/Level{N}/Script/Features`（命名空间 `Level{N}.Features`），通过 `DragItemFeatureDispatcher` / `ClickEventFeatureDispatcher` 接入；**禁止跨房间引用**，也不要把挂钩逻辑写进 `DragItem{N}`。
2. **复用白名单**：接收方挂钩槽位挂本房间 `PlacementTargetFilter`（`allowedNames` 填所有允许挂的物品预制件名，如 `["46_1058","46_1059","46_1060","46_1064","46_1065","46_1066"]`）。
3. **不占存档位**：挂钩占位直接由 `slot.childCount == 0` 判定；物品是否挂在挂钩上以及毛巾折叠/展开状态均由 `transform.parent` 推导，不占用 `statuses[]`。

## 接收方家具结构（如 `46_1055 壁架`）

| 节点 / 组件 | 要求 |
|---|---|
| `collider_1`（可选，若同时有 `通用_堆叠`） | 上层摆放面，`Layer=7`、`BoxCollider2D + Collider2DTool{N}`（`colLayer=4`、`isAdsorption=1`、`isContainer=0`），与下方挂钩碰撞体避免大面积重叠 |
| `hook_1..N`（按挂钩数量） | `Layer=7`、`RectTransform + BoxCollider2D(isTrigger=true)`，位置对齐美术挂钩中心，尺寸约 `76×76`（按美术间距微调） |
| `PlacementTargetFilter` | 挂在每个 `hook_N` 节点，`allowedNames` 填入全部可挂物品预制件名；`excludedNames` 留空 |
| `LongItemPlacement`（按需） | 当可挂物品含 `通用_旋转角度03_细长类` 时挂在 `hook_N` 上，`LongItemContainer=1`、`IsKeepVerticalItem=1`，确保挂上去保持竖直 |
| `pos/{物品名}`（可选） | 在 `hook_N` 下创建的空占位节点，用于精准覆盖某物品的挂孔/提手世界坐标；未配置时回退到 `pos/default` 或物品 `alignTopToHook + gripInset` |

## 可挂物品要求

| 组件 | 挂点与行为 |
|---|---|
| `HangableItemFeature`（本房间副本） | 挂在**全部可挂物品根节点**。实现 `IDragItemDropColliderHandler` / `IDragItemEndDragHandler` / `IClickEventLoadStatusHandler`：<br>• `OnDropCollider`：命中 `HandL`/`HandR`（且 `canHand=true`）时优先让基类处理手持；否则遍历命中的 `hook*` 槽位，过滤非空（`slot.childCount != 0`）、白名单拒绝、家具 `canPut == false` 的槽位，取**离当前位置最近的空挂钩**。<br>• `OnEndDrag`：若父节点是挂钩槽位，旋转归零（或 `hookAngle`）、对齐挂点后 `SaveData()`。<br>• `OnLoadStatus`：`root == transform` 且父节点是挂钩槽位时仅恢复位置和角度（不写存档、不播音效）。 |
| `PlacementFilterFeature`（本房间副本） | 挂在物品根节点，与 `PlacementTargetFilter` 配套拦截白名单外物品。 |
| `LongItemFeature` + `HandHoldInfoFeature`（按需） | 若物品同时命中 `通用_旋转角度03_细长类`（如炒勺、菜刀、打蛋勺），按 [long-item.md](long-item.md) 装配，并与 `hook_N` 的 `LongItemPlacement` 配合。 |
| `TowelFoldFeature`（毛巾类按需） | 若可挂物品是毛巾/软布（含 `通用_素材变化01_拖拽`，美术有展开 `{id}.png` 与折叠 `{id}_1.png` 两张图），挂在根节点：<br>• 展开/悬挂：拖起中、手持（`HandL`/`HandR`）、挂在挂钩上。<br>• 折叠：地面、台面、柜子等其他位置。<br>• **防悬空**：拖起中只切换显示贴图，**保持折叠态根节点 `sizeDelta` 与底部 `BoxCollider2D`**；落定在手上或挂钩时才切为展开尺寸。 |

## 组合与冲突

- **多选一互不干扰**：范围检测同时命中多个相邻挂钩时，按距离挂点最近选择空挂钩，避免总是抢到第一个。
- **手持优先**：靠近角色手部时优先触发手持，不被墙面挂钩截获。
- **家具随动**：`hook_1..N` 是家具子节点，装修模式移动壁架时已挂物品会自动跟随。
- **无副作用读档**：`OnLoadStatus` 只恢复表现和对齐，不写存档、不播音效、不生粒子。

## 人工补齐

- 若不同厨具挂孔位置差异大，在 `hook_N` 下建 `pos/{物品名}` 微调挂点，或调整物品 `HangableItemFeature.gripInset` / `hookLocalOffset`。
- 按实际美术微调 `hook_1..N` 的 `anchoredPosition` 和 `BoxCollider2D.size`。
- 给尚未创建或既有的可挂物品预制件（如 `46_1058/1059/1060/1064/1065/1066`）挂载 `HangableItemFeature`（毛巾另挂 `TowelFoldFeature`）。

## 验收点

- [ ] 家具端 `hook_1..N` 位置与美术挂钩一致，全部配置 `PlacementTargetFilter.allowedNames`；含细长类可挂物时配 `LongItemPlacement`。
- [ ] `hook_1..N` 不与上层 `collider_1` 大面积重叠，且不会误吞其他物品。
- [ ] 6 类（或全部白名单）物品均可拖到任意空挂钩并互斥占位（同一挂钩只能挂 1 件）。
- [ ] 拖离挂钩、重开读档、手持、装修模式移动壁架均正常；毛巾从高处松手落地折叠不悬空。
- [ ] 全部 Feature 为本房间命名空间 `Level{N}.Features` 副本，无跨房间引用。
