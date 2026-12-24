# 关键词规则卡：stove（灶台 / 烤箱加热与烹饪食物）

- 规则 id：`stove`
- 触发来源：`name` / `click` / `dragEffect` / `notes`
- 触发条件：家具具有灶台、燃气灶、电磁炉、烤箱等加热/烹饪食物功能（例如名称含「灶 / 炉 / 烤箱」，或 PRD 说明提及开火/关门加热、烹饪/烤熟食物）。
- 适用：`kind=furniture`
- 产物摘要：家具根节点挂本房间 `StoveFeature`；`DragItem{N}` 重写 `CheckIsCooking()`；`ClickEvent{N}` 在 `IsSkipEvent()` 中放行 `StoveFeature`；按需配置 `ovenDoor` / `ovenStorage` / `hobSurface` / `burnerButton` / `flames` / `burnerKnobs` / `ovenAudio`。
- 参考实现：
  - `Assets/Level43/Furniture/43_86.prefab` + `Assets/Level43/Script/Features/StoveFeature.cs` + `RoomItem.cs` + `ClickEvent43.cs`（含 `DrinkFeature.SetHeating` 加热饮品联动）
  - `Assets/Level46/Script/Features/StoveFeature.cs` + `DragItem46.cs` + `ClickEvent46.cs`（纯食物烹饪，无 `DrinkFeature` 依赖）
- 生成器现状：**人工挂载/配置**（当前 `RoomPrdPrefabGenerator` 未自动生成灶台/烤箱结构，需按本卡复制 `StoveFeature.cs` 并在家具预制件上显式配置引用）。

## 节点与组件要求

| 项 | 要求 |
|---|---|
| 组件副本 | `Assets/Level{N}/Script/Features/StoveFeature.cs`，命名空间 `Level{N}.Features`，加 `[DisallowMultipleComponent]`；**禁止跨房间引用** |
| 挂载位置 | 家具根节点（与 `DragFurniture` 同节点），通过 `ClickEventFeatureDispatcher` 与 `DragFurnitureFeatureDispatcher` 接收回调 |
| 灶台开关与火苗 | `burnerButton`（`Button + ClickButton(index={N})`）、`flames`（炉火粒子/节点，如 `ITEM_GasOven`）、`burnerKnobs`（旋钮 Transform 数组，开启时旋转 `-90°`）、可选 `burnerKnobsOn` / `burnerKnobsOff`（旋钮显隐切换节点数组） |
| 加热表面 | `hobSurface`（`collider_hob`，挂 `Collider2DTool{N}`，Layer `7`） |
| 烤箱腔体与门 | `ovenDoor`（同根节点的 `FrameOpenCloseFeature`，需与 `cabinet-open-close` 配合）、`ovenStorage`（`collider_oven`，挂 `Collider2DTool{N}`，Layer `7`）、可选 `ovenAudio`（`AudioSource`，关闭且有子物体时播放） |
| 存档位 | `statusIndex` 从 1 开始，默认 `3`（即 `statuses[2]`：`"1"` 开 / `"0"` 关），**避开** `ovenDoor` / 柜门占用的 `statuses[0]`、`statuses[1]` |
| 胶水层配合 | `DragItem{N}` 重写 `CheckIsCooking()`：检测 `GetComponentInParent<StoveFeature>()?.IsHeatingItem(transform)`（否则回退 `base.CheckIsCooking()`）；`ClickEvent{N}` 的 `IsSkipEvent(trans)` 对 `StoveFeature` 返回 `true`（由 `StoveFeature.OnCSCall` 自行上报前后事件） |

## 行为（StoveFeature）

- **烤箱加热**：当 `ovenDoor != null && !ovenDoor.IsOpen && !ovenDoor.IsTransitioning` 时，收集 `ovenStorage` 下的可烹饪食物；若 `ovenStorage.childCount > 0` 且门关闭，播放 `ovenAudio`。
- **灶台加热**：点击 `burnerButton` 切换炉火并写入 `UpdateStatus(data, statusIndex, "1"/"0")`，同步 `flames` 与 `burnerKnobs`；开启时收集 `hobSurface` 下的可烹饪食物。
- **食物筛选与调用**：遍历子级 `FoodComponent`（未在拖拽中、`data != null`、非包装态 `FoodDefine.Pack`，且存在 `FoodDefine.Cooked` 或 `FoodDefine.CookedPiece` 子节点），调用 `food.CookFood(true/false)`。
- **饮品联动（可选）**：若本房间存在 `DrinkFeature.cs`（参考 `Level43`），同步收集 `DrinkFeature` 调用 `drink.SetHeating(true/false)`，并在 `DragItem{N}.TriggerEnterPost` 中刷新一次 `drink.SetHeating(CheckIsCooking())`。
- **侧栏与生命周期**：`furniture.isInMenu` 时忽略交互与加热；`OnLoadStatus` 只恢复外观与刷新热源、不播音效不写档；`OnDisable` 退订门事件、停止刷新协程、关闭所有正在烹饪的食物与 `ovenAudio`。

## 组合与冲突

- 常与 `cabinet-open-close`（烤箱门 `FrameOpenCloseFeature`）、`storage-stack`（`collider_hob` / `collider_oven`）、`food`（物品侧 `FoodComponent`）配合。
- 存档位必须与同家具上所有 `FrameOpenCloseFeature` / `WaterFixtureFeature` 等组件的 `statusIndex` 错开。

## 人工补齐

- 本房间 `StoveFeature.cs` 副本与 `DragItem{N}.CheckIsCooking()`、`ClickEvent{N}.IsSkipEvent()` 挂载。
- 在家具预制件上绑定 `ovenDoor`、`ovenStorage`、`hobSurface`、`burnerButton`、`flames`、`burnerKnobs`、`ovenAudio` 引用并核对 `statusIndex`。
- 若房间有 `DrinkFeature`，补充饮品加热联动。

## 验收点

- [ ] `matchedRules` 含 `stove`。
- [ ] 本房间存在 `StoveFeature.cs` 副本且无跨房间引用，`StoveFeature` 挂在家具根节点。
- [ ] `DragItem{N}` 已重写 `CheckIsCooking()`，`ClickEvent{N}` 的 `IsSkipEvent()` 已放行 `StoveFeature`。
- [ ] `statusIndex` 与同家具其他开合/水具组件不冲突。
- [ ] 关门烤食物、开火煮食物正常触发；拖出、开门、关火或 `OnDisable` 时停止加热与音效；侧栏预览不触发交互。
