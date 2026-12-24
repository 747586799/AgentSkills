# 关键词规则卡：elevator（电梯门滑动开关与跨层乘梯 `ElevatorFeature` + `ElevatorRoomFeature`）

- 规则 id：`elevator`
- 触发来源：`name` / `click` / `dragEffect` / `notes`
- 触发条件：固定家具电梯、电梯门、电梯按钮（如名称为「电梯」「电梯门」「电梯按钮」，或 PRD 单击/拖拽交互说明含电梯开关门、点击楼层按钮传送/切层、「见系统文档电梯部分」等）。
- 适用：`kind=furniture`（固定家具 `isFixed=true`，`type=Floor`）
- 产物摘要：
  - **电梯家具预制件** `{N}_{编号}.prefab`：根节点挂本房间 `ElevatorFeature` + 公共 `DoorField`（有顶灯时并列挂 `LightFeature`）；子节点按遮挡顺序建立 `outline`、`mask/floor`（轿厢裁剪与常驻承载区）、可选 `btn1/open`（顶灯）、`icon`（底槛 / `DoorField.openRect`）、`doorButton`（`left`/`right` 滑动门 + `leftEdge`/`rightEdge` 侧边关门点击条 + `blockmask` 物理阻挡，兼作 `DoorField.closeRect`）、`floorButtons`（楼层按钮面板）、`icon_1`（最前层门框前景）。
  - **场景级房间电梯组件**：每层场景 `Level{N}Page_1..K.unity` 的 `GameUI`（与 `NewUIController{N}` 同节点）挂本房间 `ElevatorRoomFeature`（`[DefaultExecutionOrder(-1000)]`），配置同一套 `furnitureName`、`defaultElevators`（各层默认电梯 `FurnitureData`）及本层 `floorButtonPanelOffset`；`StreamingAssets/Level{N}_furnituredata.json` 同步写入各层电梯记录。
  - **控制器胶水层**：`NewUIController{N}` 重写 `MoveLiftItem(string toFloor)` 转交 `ElevatorRoomFeature.MovePassengers`，并在 `Start()` / `LoadItemsFinish()` 编排乘梯到站视口对齐（`FocusArrivalElevator`）、自动开门（`OpenOnArrival`）与延后开箱引导（`boxGuidePending`）。
- 参考实现：
  - `Assets/Level35/Furniture/35_3062.prefab`
  - `Assets/Level35/Script/Features/ElevatorFeature.cs`
  - `Assets/Level35/Script/Features/ElevatorRoomFeature.cs`
  - `Assets/Level35/Script/NewUIController35.cs`
  - `Assets/Level35/Level35Page_1.unity`、`Assets/Level35/Level35Page_2.unity`（`GameUI` 节点）与 `Assets/StreamingAssets/Level35_furnituredata.json`
- 生成器现状：**人工挂载/配置**（当前 `RoomPrdPrefabGenerator` 未自动生成电梯结构；若 PRD 将「电梯门」与「电梯按钮」拆成两行，按钮面板合并入电梯预制件 `floorButtons` 子节点，不单独生成第二个预制件）。

## 1. 预制件层级结构与遮挡顺序（以 `35_3062` 为基准）

兄弟节点顺序直接决定「轿厢内乘员 ← 滑动门扇 ← 门框前景」的渲染遮挡关系，**`mask` 必须排在 `doorButton` 和 `icon_1` 之前**：

```
{N}_{编号}                     Layer 5 | RectTransform(底边薄条 W×100) + Image(a=0,raycast=0) + UGUIDrag + DragFurniture{N}(isFixed=1,type=Floor) + DoorField + ElevatorFeature (+ 可选 LightFeature)
├ outline                      Layer 5 | active=0，Image + MyOutline(outline.mat)，整门框尺寸
├ mask                         Layer 5 | RectMask2D，轿厢开口可视裁剪区（如 750.2×1206）
│  └ floor                     Layer 7 (ColiiderLayer) | PolygonCollider2D/BoxCollider2D(isTrigger=1) + Collider2DTool{N}(colLayer=0, isContainer=0, isAdsorption=0)，轿厢承载区（名称路径固定 mask/floor，常驻启用）
├ btn1                         Layer 5 | （可选顶灯）Image(a=0,raycast=1) + Button + ClickButton(index={N}_{编号})
│  └ open                      Layer 5 | active=0，顶灯亮起贴图 Image(raycast=0)（可含光束子节点 open_1）
├ icon                         Layer 5 | 底槛薄条 (W×100)，Image(a=0,raycast=0)，供 DoorField.openRect 引用
├ doorButton                   Layer 5 | 门洞尺寸 (doorW×doorH)，Image(a=0,raycast=0) + Button + ClickButton(index={N}_{编号}_door)，供 DoorField.closeRect 引用
│  ├ left                      Layer 5 | 左门扇 Image(Type=Filled, Horizontal, FillOrigin=Right(1), fillAmount=1)，尺寸 (doorW/2, doorH)
│  ├ right                     Layer 5 | 右门扇 Image(Type=Filled, Horizontal, FillOrigin=Left(0), fillAmount=1)，尺寸 (doorW/2, doorH)
│  ├ leftEdge                  Layer 5 | 左门边常驻点击条 (-doorW/2, 0)，size=(100, doorH)，Image(a=0, raycast=1)
│  ├ rightEdge                 Layer 5 | 右门边常驻点击条 (+doorW/2, 0)，size=(100, doorH)，Image(a=0, raycast=1)
│  └ blockmask                 Layer 7 (ColiiderLayer) | size=(doorW, doorH)，BoxCollider2D(isTrigger=0) + Collider2DTool{N}(colLayer=1)，关门/运动时激活
├ floorButtons                 Layer 5 | 楼层按钮面板（运行期叠加 ElevatorRoomFeature.FloorButtonPanelOffset）
│  ├ 1..K（可达楼层）           Layer 5 | Image(a=0,raycast=1) + Button + ClickButton(index={N}_{编号}_floor{F})
│  │  ├ normal                 Layer 5 | 未按下贴图 Image(raycast=0)（RefreshButtons 按子节点名 "normal" 自动显隐）
│  │  └ selected               Layer 5 | active=0，按下高亮贴图 Image(raycast=0) + NightLight（可带 glow 子节点 + NightLight）
│  └ M（未开放楼层，可选）       Layer 5 | Image(a=0,raycast=1) + Button(interactable=0，不挂 ClickButton)，含 normal / selected / forbit(封条贴图)
└ icon_1                       Layer 5 | 最前层门框前景 Image(raycast=0)，压住滑动门外侧与轿厢边缘
```

## 2. 电梯门逻辑（`ElevatorFeature` + `DoorField`）

| 项 | 规则与参数要求 |
|---|---|
| 组件副本 | `Assets/Level{N}/Script/Features/ElevatorFeature.cs`，命名空间 `Level{N}.Features`，`[DisallowMultipleComponent]`，挂家具根节点；实现 `IClickEventCSCallHandler`、`IClickEventLoadStatusHandler`、`IDragFurnitureBeforePutInRoomHandler` |
| 双门滑动与 `Filled` 自裁剪 | 设单扇门宽 `w = doorW / 2`（`35_3062` 为 `425`）、开门露边比例 `openFillAmount`（默认 `0.17`）：<br>• 关门坐标：`leftClosedPosition = (-w/2, 0)`，`rightClosedPosition = (+w/2, 0)`，`fillAmount = 1`<br>• 开门滑动距离：`slide = w * (1 - openFillAmount)`；开门坐标：`leftOpenPosition = (-w/2 - slide, 0)`，`rightOpenPosition = (+w/2 + slide, 0)`（`35_3062` 为 `(-565.25, 0)` / `(565.25, 0)`）<br>• 左门 `Image` 配 `Filled + Horizontal + FillOrigin=Right(1)`，右门配 `FillOrigin=Left(0)`；`MoveDoor(open)` 用 `DOTween.Sequence` 同步线性补间 `DOLocalMove` 与 `DOFillAmount(open ? openFillAmount : 1f, doorDuration)`，使滑入墙体一侧自动裁切，门框内保留 `w * openFillAmount` 露边 |
| 点击命中与轿厢透传 | `doorButton` 自身 `Image.raycastTarget` **必须为 `0`**（靠子节点图形冒泡点击）：<br>• **关门态 / 门运动中（`blocked = true`）**：`leftDoorImage.raycastTarget = rightDoorImage.raycastTarget = true`，点击整扇门任意处均可开门<br>• **开门态（`blocked = false`）**：左右门扇 `raycastTarget = false`，中央轿厢不挡射线，玩家可直接拖拽 `mask/floor` 内的人物与物品；两侧 `leftEdge` / `rightEdge` 保持 `raycastTarget = true` 常驻，点击门边即可关门 |
| 阻挡同步与 `DoorField` | • `mask/floor` **常驻启用**，禁止在关门时禁用或隐藏，防止已入厢乘员掉出承载区<br>• `SetDoorBlocking(blocked)` 同步切换 `blockMask.SetActive(blocked)`（Layer `7` 挡外部落物）与 `doorField.isOpen = !blocked`<br>• 根节点 `DoorField`：`closeRect = doorButton`（关门/运动时遮挡整个门洞，拦截拖入与穿透拾取），`openRect = icon`（开门时仅底槛薄条） |
| 跨层共享门状态键 | 门状态不写入 `FurnitureData.status.statuses`（`statuses[0]` 留给顶灯 `LightFeature`），而是通过 `SQLite.Instance.GetValue/SetValue(controller.AppId, doorStateKey, true)` 独立读写（如 `doorStateKey = "elevator_{编号}_door_open"`），同房间各层共用，初次默认开门（`true`） |
| 楼层按钮与装修模式 | • `LateUpdate` 监听 `controller.isDecorate`：装修模式下可正常开关门，但所有楼层按钮禁用<br>• `Busy`（`m_DoorMoving \|\| m_Travelling \|\| ArrivalPending`）期间禁用门与楼层按钮，忽略重复点击<br>• `RefreshButtons`：平时高亮当前层 `controller.floorIndex`（且当前层按钮 `interactable = false`），出发期间高亮目标层 `m_TargetFloor`；自动切换按钮下 `normal` 与 `selectedVisual`<br>• 点击目标层校验 `controller.floorContent.Find(floor.ToString())` 存在且激活 → 播 `object_common_pop` → `Depart` 协程：若门开着先关门（`object_door_slide`）→ 等门关毕 + `departurePause`（`0.5s`）→ **预写 `WriteDoorState(true)`**（保证目标层到站开门，且 `OnDisable` 以 `m_SwitchRequested \|\| ArrivalPending \|\| m_IsOpen` 保护共享键不被源场景卸载覆写）→ 调 `controller.SwitchFloorByLift(floor.ToString(), 0f)` |

## 3. 房间级电梯与跨层乘员搬运（`ElevatorRoomFeature` + `NewUIController{N}`）

| 项 | 规则与参数要求 |
|---|---|
| 组件与挂载位置 | `Assets/Level{N}/Script/Features/ElevatorRoomFeature.cs`，命名空间 `Level{N}.Features`，必须带 `[DefaultExecutionOrder(-1000)]` 与 `[DisallowMultipleComponent]`；挂载在**每一层场景**（`Level{N}Page_1.unity`、`Level{N}Page_2.unity`…）的 `GameUI` 节点（与 `NewUIController{N}` 同节点），确保 `Start()` 在 `NewUIController.Start()` 之前执行 |
| 默认电梯补齐（`EnsureDefaultElevators`） | • `furnitureName`：填 `"{N}_{编号}"`<br>• `defaultElevators`（`FurnitureData[]`）：各层场景填入**同一套完整楼层默认记录**（`floor=1..K`、`parent="floor"`、`grandparent="Content"`、`from="default"`、`isFixed=true`、各层 `position`），并与 `StreamingAssets/Level{N}_furnituredata.json` 一致<br>• 启动时按 `(name == furnitureName && floor == definition.floor)` 查重，仅补缺失楼层（UUID 冲突时重新生成 `Guid`），**保留已有存档的 `id`、灯光 `status` 与位置**<br>• `floorButtonPanelOffset`：按楼层场景配置按钮面板偏移（`ElevatorFeature.Initialize` 叠加到 `floorButtonPanel.anchoredPosition`） |
| 轿厢注册（`RegisterCarrier`） | `ElevatorFeature.Initialize()` 调用 `m_Room.RegisterCarrier(m_Furniture, passengerFloor)`；`RegisterCarrier` 强制校验 `elevator.data.name == furnitureName`、`elevator.data.floor == controller.floorIndex` 且 **`carrier == elevator.transform.Find("mask/floor")`**（承载节点路径不可改名） |
| 跨层搬运乘员（`MovePassengers`） | • `NewUIController{N}` 重写 `MoveLiftItem(string toFloor)`：有 `ElevatorRoomFeature` 时转发 `elevator.MovePassengers(int.Parse(toFloor))` 并 return（不走基类 `listLift` 置 `floor=100` 逻辑）<br>• 只遍历 `mask/floor` 子树内的 `NewDragToolPlayer` 与 `DragItem`（不搬运 `DragFurniture`，不按矩形范围猜测）：<br>  1. **角色**：校验 `data.room == controller.AppId && data.floor == controller.floorIndex`，保存局部变换、`MainAppUtil.GetParentNode(transform, out data.parentid)`、`depth` 并调 `CaptureRoomFloorPosition()`；**仅当 `data.parentid == sourceElevatorId` 时替换为目标层电梯 `target.id`**（保持角色手持与内部层级不变），设 `data.floor = targetFloor` 并 `PlayerDataManager.Instance.UpdateUnit(data)`<br>  2. **物品**：仅保存已在 `itemDataManager` 登记的真实物品，且跳过角色已穿戴衣物（`DragCloth.IsWorn`）；先 `item.SaveData(false)`，再把直属源电梯的 `parentid` 映射为 `target.id`，设 `item.data.floor = targetFloor` 并 `itemDataManager.UpdateUnit(item.data)` |
| 到站视口定位、开门与开箱引导 | • `ElevatorRoomFeature.Start()` 检测 `PlayerPrefs("SwitchMode") == "up_down_lift"` 且 `LastFloor >= 0 && LastFloor != controller.floorIndex` 时置 `HasPendingArrival = true`（此时 `ElevatorFeature.Initialize` 首帧先保持关门态）<br>• `NewUIController{N}`（参考 `NewUIController35`）：`Start()` 检测到 `arrivingByLift` 时暂存 `guideBox`、置 `boxGuidePending = true` 并清空 `guideBox`，调 `base.Start()` 后启动 `HandleLiftArrival` 协程 → 等首帧布局后调 `elevator.FocusArrivalElevator()` 将视口中心对齐目标电梯 X → 等 `LoadItemsFinish` 与 `[LoadingPage]` 结束 → 调 `elevator.OpenOnArrival()` 播放到站开门动画 → 开门完成后恢复 `guideBox` 并按需执行 `GuildToBoxImmediately()`，最后置 `boxGuidePending = false` |

## 4. 组合与冲突

- **与 `lamp`（电梯顶灯）**：顶灯挂同一根节点的 `LightFeature`（占用 `statuses[0]`，`btn1` + `btn1/open`），电梯门状态走 SQLite `doorStateKey`，存档互不冲突。
- **PRD 拆分「电梯门 + 电梯按钮」两行**：如 PRD 同时出现 `电梯门` 行与 `电梯按钮` 行（例如 `1108 电梯门` + `1109 电梯按钮`），两行 `matchedRules` 均记 `elevator`；实际按 `35_3062` 合并为单个电梯预制件（按钮做在子节点 `floorButtons` 内），按钮行的 `缺少预制件` WARN 在交付报告中注明“已合并入电梯预制件 `floorButtons`”，不要多建空壳按钮预制件。
- **未开放楼层 / 单层滑动门**：暂未开放的楼层按钮不配入 `ElevatorFeature.floorButtons`，设 `Button.interactable = false`、不挂 `ClickButton` 并覆盖 `forbit` 封条贴图；若房间只有单层且无跨层切层需求，先与策划确认仅做单层开关门（如 `SlidingDoorFeature` 或只保留门开关不配 `floorButtons`）还是预留多层结构。

## 5. 人工补齐

- 复制 `ElevatorFeature.cs` 与 `ElevatorRoomFeature.cs` 到 `Assets/Level{N}/Script/Features/` 并改为 `namespace Level{N}.Features`，更新 `doorStateKey` 与 `furnitureName` 默认值，禁止跨房间引用 `Level35`。
- 按第 1 节层级搭建电梯预制件，核对 `mask/floor`（Layer `7`）、`doorButton/blockmask`（Layer `7`）、`doorButton`（自身 `Image.raycastTarget=0`，`left`/`right` `Filled` 参数与开闭坐标，`leftEdge`/`rightEdge` `raycastTarget=1`）、`DoorField`（`openRect=icon`、`closeRect=doorButton`）及 `floorButtons` 引用。
- 在所有楼层场景 `GameUI` 上挂载并配置 `ElevatorRoomFeature`（同一套 `defaultElevators` 与各层 `floorButtonPanelOffset`），同步写入 `StreamingAssets/Level{N}_furnituredata.json`。
- 在 `NewUIController{N}` 接入 `MoveLiftItem` 转发与 `HandleLiftArrival` 到站对齐/开门/开箱引导协程。

## 6. 验收点

- [ ] 命中的电梯门/电梯按钮行 `matchedRules` 含 `elevator`。
- [ ] `Assets/Level{N}/Script/Features/` 下存在本房间 `ElevatorFeature.cs` 与 `ElevatorRoomFeature.cs` 副本，无跨房间引用。
- [ ] 电梯预制件中 `mask` 排在 `doorButton` 和 `icon_1` 之前；承载区路径固定为 `mask/floor` 且常驻启用；`mask/floor` 与 `doorButton/blockmask` 的 Layer 均为 `7`。
- [ ] `doorButton` 自身 `Image.raycastTarget=0`；开门态中央轿厢可正常拖拽人物与物品，点击两侧 `leftEdge`/`rightEdge` 可关门；关门态 `blockmask` 激活且 `DoorField.isOpen=false` 阻挡外部拖入；装修模式下可开关门但楼层按钮禁用。
- [ ] 各层场景 `GameUI` 已挂 `ElevatorRoomFeature`（`[DefaultExecutionOrder(-1000)]`）并配置完整 `defaultElevators`，与 `Level{N}_furnituredata.json` 一致。
- [ ] `NewUIController{N}` 已重写 `MoveLiftItem` 并处理到站 `FocusArrivalElevator` + `OpenOnArrival`；人物、手持物、轿厢物品跨层后局部位置与父级映射正确，角色穿戴衣物不脱离，到站自动开门。
