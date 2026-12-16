# 房间家具 / 物品与 Feature 开发规则

适用于 `Assets/Level{N}` 下所有家具、物品、箱体预制件与其交互实现。以 `Assets/Level35/Script/Features` 为参考实现。

## 1. 房间隔离（硬约束）

- 房间代码与资源**不得引用其他房间**（`Level{M}`，M≠N）的脚本、预制件、材质、贴图、音频名。
- 跨房间复用的能力只能放在公共层：`Assets/Script/**`、`Packages/**`、`Assets/MainApp/**`、`Assets/Prefabs/**`。
- 需要的行为如果只存在于别的房间，复制到本房间 `Script/Features` 并改名/改注释，**不要直接引用**。
- 运行期资源一律按名从本房间包加载：
  `"level" + controller.nowLevel + "/level" + controller.nowLevel + "_items.unity3d"`。
- 场景不得内嵌本房间的可拖预制件（PrefabInstance 会与 `level{N}_items` 形成跨包依赖）；固定家具写 `StreamingAssets/Level{N}_furnituredata.json`。
- 音效/音乐名属于本房间（`room{N}_x`），不要硬编码别房间音名。

## 2. 目录与命名

```
Assets/Level{N}/Furniture/{N}_{PRD编号}.prefab
Assets/Level{N}/Item/{N}_{PRD编号}.prefab
Assets/Level{N}/Furniture/{N}_big_{区域}.prefab
Assets/Level{N}/Item/{N}_small_{区域}.prefab
Assets/Level{N}/Script/Features/*.cs     命名空间 Level{N}.Features
```

- 同编号多份且美术有差异才加 `_1.._n`；实例数必须等于 PRD 数量。
- 多层房间：`Level{N}Page_1/2` + `Furniture2/Item2` + `{N}_big_2_x`。
- 预制件 `Data.name` 必须等于文件名（运行期按名加载）。
- `pos` 下是**空占位节点**（只有 Transform），不是预制件实例。

## 3. 家具 / 物品结构基线

家具根节点：`Image + UGUIDrag + DragFurniture{N} + PolygonCollider2D(可选)`，固定子节点：

| 节点 | 要求 |
|---|---|
| `outline` | 必须有，`Image + MyOutline`，材质 `MainApp/Comm/Matrial/outline.mat` |
| `icon` | 必须有，真实显示 |
| `icon/btnFlip` | 仅「装修模式下能否翻转=Y」 |
| `collider_N` | 台面/收纳：`BoxCollider2D + Collider2DTool{N}`，`colLayer=4`、需要时 `isContainer=1` |
| `size` | 容器口尺寸约束（配 `checkWidth`） |
| `btn1/btn2` | `Button + ClickButton(index=预制件名)` |
| `cabinet/door1..N` | `AnimFrame`，配 `FrameOpenCloseFeature` |
| `trashroom`/`sitroom`/`toiletroom` | 交互区域 `BoxCollider2D`，名字固定 |

物品根节点：`Image + Rigidbody2D + BoxCollider2D + UGUIDrag + DragItem{N}`，子节点 `icon`、`size`、按需 `collider`/`pos`/状态图层。

固定家具：`isFixed=1`（`DragValidCheck` 直接返回 false），不进箱，写 `furnituredata.json`（可用 `Tools/房间生成/房间家具数据生成` 从场景 `Content/{wall|floor|top|carpet}` 烘焙）。
放置位置 → `FurnitureType`：地板 Floor、墙面 Wall、天花板 Top、贴地 Carpet。

## 4. Feature 组件

### 4.1 放置与分发

- Feature 必须挂在**物品/家具根节点**；分发器只遍历根节点组件，挂子节点收不到回调。
- 点击/读档：`ClickEventFeatureDispatcher`（`ClickEvent` 调用），实现 `IClickEventCSCallHandler` / `IClickEventLoadStatusHandler`。
- 物品拖拽：`DragItemFeatureDispatcher`，按需实现 `IDragItem*Handler`（BeginDrag/EndDrag/HoverCollider/DropCollider/TriggerEnterPost…）。
- 家具拖拽：`DragFurnitureFeatureDispatcher`（BeginDrag/BeforePutInRoom/ColliderContentChanged）。
- 手持与落位角度：`IHandHoldInfoProvider`、`IDragItemPlacementAngleProvider`。

### 4.2 编写规范

1. 一个组件只做一件事；命名空间 `Level{N}.Features`；加 `[DisallowMultipleComponent]`。
2. 节点引用用 `[SerializeField]` 显式配置；只有箱子这类结构固定的允许 `transform.Find("btn1")`。
3. 点击匹配用 `obj == 按钮.gameObject`，**不要依赖 `num`**。
4. 侧栏预览必须忽略：`item.isInMenu` / `furniture.isInMenu` 直接 return。
5. `OnLoadStatus` 只恢复表现：不播音效、不生成粒子、不写存档；箱子类校验 `root == transform`。
6. 状态写入统一走 `controller.itemDataManager/furnitureDataManager.UpdateStatus(data, index, value)`，`index` 从 1 开始；无记录时保留预制件默认表现。
7. 组合用 public 事件（`ToggleRequested`/`StateApplied`/`TransitionCompleted`），禁止直接调用另一个 Feature 的私有成员。
8. 生成物品统一走 `FeatureUtility.CreateRoomItem`，或 Instantiate → `SetParent(cont)` → `AddItem` → `SetItemLightMat` → 填 `ItemData` → `SaveData`。
9. `OnDisable` 必须收尾：作废异步请求（`m_RequestGeneration++`）、`Kill` 补间、退订事件、停循环音效。
10. 不写死房间号；资源路径用 `controller.nowLevel`。

### 4.3 存档位约定

| 位 | 用途 | 例 |
|---|---|---|
| `statuses[0]` | 开关/灯/开盖/曲目：0 关，1~N 开 | Light、OpenClose、ItemBox、AudioFurniture |
| `statuses[1]` | 液体类型：0 普通 / 1 热 / 2 气泡 | `FeatureUtility.LiquidType` |
| `statusIndex` 独立位 | 多门/多抽屉各自一位 | `FrameOpenCloseFeature.statusIndex` |

新增 Feature 必须挑一个未被占用的位，并在注释中写明。

## 5. 交互选型（优先复用）

| PRD 需求 | 组件 |
|---|---|
| 点亮/熄灭 | `LightFeature` |
| 简单开合换图 | `OpenCloseFeature` |
| 帧动画开合（门/盖/柜门） | `FrameOpenCloseFeature` |
| 拖拽旋转/粒子/循环音效 | `DragEffectFeature`（不要再用旧 `DragToolPerformance`） |
| 点击出纸/出卡 | `PaperDispenserFeature` / `CardDispenserFeature` |
| 拆包装 | `UnwrapFeature` |
| 揉团/展开 | `PaperCrumpleFeature` |
| 食物 / 饮品 / 接水 | `FoodComponent` / `DrinkFeature` / `WaterCupFeature` |
| 垃圾桶/马桶/消防箱/闸机/贩卖机/复印机/电梯/钢琴/音响 | `TrashCanFeature` / `ToiletFeature` / `FireCabinetFeature` / `TurnstileFeature + AccessCardFeature` / `VendingMachineFeature` / `CopyMachineFeature` / `ElevatorFeature + ElevatorRoomFeature` / `PianoFeature` / `AudioFurnitureFeature` |
| 纸张手持外观 / 书本竖放 / 细长物 | `HandPaperVisualFeature` / `ShelfBookFeature` / `LongItemFeature + HandHoldInfoFeature` |
| 拍照 / 喷漆 / 染发 | `CameraFeature + PhotoFeature` / `SprayPaintFeature + PaintableModelFeature` / `HairDyeFeature` |
| 箱子 | 大箱 `FurnitureBoxFeature`；小箱 `SmallBoxFeature + ItemBoxFeature` |

## 6. 房间胶水层边界

- 允许：`DragItem{N}`、`DragFurniture{N}`、`NewUIController{N}`、`ClickEvent{N}`、`Collider2DTool{N}`。
- 只放无法组件化的一次性逻辑（落位合法性、楼层/电梯、排序屏障、天气锚点），禁止把交互写进派生类。
- 派生类重写父类接口前先调用 `base`；不确定是否覆盖基类逻辑时不要重写 `Awake/Update`。

## 7. 提交前自检

1. 预制件内没有 `Level{M}`（M≠N）的脚本/资源引用。
2. Feature 挂在根节点，且只通过 Dispatcher 接收事件。
3. 点击忽略侧栏；`OnLoadStatus` 无副作用；存档位未冲突。
4. `OnDisable` 已作废异步/补间/事件。
5. 场景无本房间预制件实例；AB 标签只有 `level{N}_items` / `mainapp_level{N}page_scene` / `level{N}_bgm`。
6. 数量与 PRD 一致；小箱 `pos` 已整理；固定家具已写 json。

## 8. 已知待整改（Level35）

- `35_1029` 及两个场景使用 `Level38/Script/Collider2DTool38`，应换成 `Collider2DTool35`。
- `35_1094`、`35_1094_1`、`35_3107` 使用 `Level32/Script/Mono/SyncLocalScaleByNodes`，应复制为本房间 Feature。
- `35_1094`、`35_1094_1` 的 `Level38/Script/Mono/BGM38` 应删除（`AudioFurnitureFeature` 已含距离衰减）。
- `Assets/Level35/Level35` 是整房间重复副本，需删除。
- `DragItem35` 中硬编码 `"35_1029"`、`"35_1002"`，建议改为配置字段或 Feature。
