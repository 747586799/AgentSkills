# 关键词规则卡：placement-filter（物品白名单放置限制 / 细长物容器）

- 规则 id：`placement-filter`
- 触发来源：PRD「程序Notes」对接收方限定可放物品（如 `44_97 牙刷杯` 的「只能收纳96-牙刷」，Level8 杂志架的「仅可放杂志和报纸」）；或容器需要按细长物容器收纳（细长物放入后保持竖直）。
- 适用：接收方家具/物品（`collider`/`collider_1`）；同时每个可拖拽物品根节点自动挂 `PlacementFilterFeature`。
- 参考实现：Level8 的 `RoomPlacementTarget` + `RoomPlacementFeature` 白名单模式；数据层与校验层作为**本房间 Feature 副本**放在 `Assets/Level{N}/Script/Features`（命名空间 `Level{N}.Features`，参考 Level44 的 [PlacementTargetFilter.cs](file:///Users/gongzhang/Documents/UnityProject/toca010-unity-lua/Assets/Level44/Script/Features/PlacementTargetFilter.cs) / [PlacementFilterFeature.cs](file:///Users/gongzhang/Documents/UnityProject/toca010-unity-lua/Assets/Level44/Script/Features/PlacementFilterFeature.cs)），**不要放到公共层**。

## plan 字段

- `placementAllowedNames` / `placementExcludedNames` 由模型按 PRD「程序Notes」填写：出现「只能收纳96-牙刷」「仅可放杂志和报纸」等接收方限定时，把允许的物品预制件名逗号分隔写入 `placementAllowedNames`（如 44_97 填 `44_96`）；需要排除某些物品时写 `placementExcludedNames`；其余行留空。
- `longItemContainer` / `keepLongItemVertical`：**`commonRule` 含 `通用_收纳_敞口` 时，`plan_assets.py` 自动将 `longItemContainer` 置 `true`**（必须在 `collider` 上挂 `LongItemPlacement` 并勾选 `LongItemContainer = 1`）；`keepLongItemVertical` 仅在容器需要让细长物保持竖直时由模型置 `true`（如 44_97 牙刷杯收纳 44_96 牙刷；一般敞口容器保持 `false`）。

## 组件要求

| 项 | 要求 |
|---|---|
| `PlacementTargetFilter`（本房间 `Assets/Level{N}/Script/Features/PlacementTargetFilter.cs`，命名空间 `Level{N}.Features`） | 挂在**接收方碰撞体节点**（`collider` / `collider_1`，如 44_97 的 `collider`）；字段 `allowedNames`（为空不限制）、`excludedNames`（优先拒绝）；物品引用名为预制件名，如 `44_96` |
| `PlacementFilterFeature`（本房间 `Assets/Level{N}/Script/Features/PlacementFilterFeature.cs`，命名空间 `Level{N}.Features`） | 挂在**每个可拖拽物品根节点**，实现 `IDragItemTriggerColliderValidator`：`TriggerColliderValid` 读取目标节点 `PlacementTargetFilter`，不在 `allowedNames` 或命中 `excludedNames` 时返回 `false`；目标无过滤器时放行。参考 Level8 `RoomPlacementFeature.TriggerColliderValid` |
| `LongItemPlacement`（公共层） | `commonRule` 含 `通用_收纳_敞口` 时**必挂**在接收方 `collider` 上并勾选 `LongItemContainer = 1`；需要细长物竖直收纳时同时勾选 `IsKeepVerticalItem = 1`，与 `LongItemFeature` 配合保持竖直（参考 44_18 `collider_1`、44_97 `collider`、46_1014_1 `collider`） |
| 自动生成 | `RoomPrdPrefabGenerator.EnsurePlacementFilter`：给所有生成物品根节点自动挂 `PlacementFilterFeature`；plan 的 `placementAllowedNames`/`placementExcludedNames` 非空时在 `collider`（回退 `collider_1`）挂 `PlacementTargetFilter` 并写名单。`EnsureLongItemPlacement`：plan 的 `longItemContainer`/`keepLongItemVertical` 为 `true` 时在 `collider`（回退 `collider_1`）挂 `LongItemPlacement` 并写两个开关 |
| 示例 | `44_96 牙刷`：`通用_旋转角度03_细长类`（32×185 纵向美术，`LongItemFeature.defaultOrientation=Vertical`、`triggerType=Range` 对调）；`44_97 牙刷杯`：`collider` 为 `Collider2DTool44` 容器（`colLayer=4`、`isContainer=1`、`isAdsorption=0`），`PlacementTargetFilter.allowedNames=["44_96"]`、`LongItemPlacement(LongItemContainer=1, IsKeepVerticalItem=1)`；`44_98 牙膏`：普通物品 |

- 房间隔离：`PlacementFilterFeature`、`PlacementTargetFilter` 必须放在本房间 `Assets/Level{N}/Script/Features`（命名空间 `Level{N}.Features`），其他房间使用时从 Level44 复制并改命名空间，禁止跨房间引用；生成器通过 `Level{N}.Features.*` 查找，缺文件时只告警。`LongItemPlacement` 是已有公共层组件（`Assets/Script/NewDecorate/Feature/LongItem/LongItemPlacement.cs`），直接复用。不要为了白名单改 `DragItem{N}`。
- 已有房间物品补齐：新生成器会把 `PlacementFilterFeature` 挂到新生成物品；若房间内此前已有物品预制件，需要统一补挂该组件，否则旧物品拖到带 `PlacementTargetFilter` 的接收方时不会被拦截（Level44 已对全部 98 个物品补齐）。
- 接收方名单由模型从 PRD「程序Notes」填写；名单为空时 `PlacementTargetFilter` 不产生限制。杯口/容器 collider 的几何与 `size` 开口仍需按美术微调。
- 白名单只影响落位校验（`TriggerColliderValid`）；其他容器的 `isContainer=1` 行为、长条物竖直行为与普通落位一致。

## 组合与冲突

- 接收方若同时是收纳容器（`通用_收纳_*`），`collider` 仍按 `storage-stack.md` 配置 `isContainer=1`；`PlacementTargetFilter`/`LongItemPlacement` 挂在同一个 `collider` 上。
- 细长物物品自身按 `long-item.md` 补 `LongItemFeature` + `HandHoldInfoFeature`，放入带 `LongItemPlacement` 的容器时保持竖直。
- 硬约束：禁止把白名单逻辑写进 `DragItem{N}`；组件必须为本房间副本，不放公共层。

## 人工补齐

- 接收 collider 的杯口位置与 `size` 开口按美术调整。
- 房间既有旧物品补挂 `PlacementFilterFeature`（否则不会被白名单拦截）。
- 本房间 `PlacementTargetFilter.cs` / `PlacementFilterFeature.cs` 副本。

## 验收点

- [ ] `matchedRules` 含 `placement-filter`（按需）；接收方名单与 Notes 一致，写入了正确 plan 字段。
- [ ] 接收方 `collider`/`collider_1` 挂 `PlacementTargetFilter`（名单正确）与按需的 `LongItemPlacement`。
- [ ] 所有物品根节点有 `PlacementFilterFeature`（含房间既有旧物品）。
- [ ] 本房间 Feature 副本存在；无跨房间引用。
- [ ] collider 几何/`size` 开口已列入人工待补清单。
