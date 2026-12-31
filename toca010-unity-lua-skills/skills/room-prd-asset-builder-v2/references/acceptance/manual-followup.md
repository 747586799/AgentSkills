# 生成后仍需人工补齐清单（脚本不会猜）

每命中对应关键词卡时，把对应人工项写入交付说明；不要因为生成器已自动补结构就认为完成。

- **通用_染发**：本房间 `HairDyeFeature.cs` 源码副本与美术复核（结构已由 `EnsureHairDye` 自动补齐，但 `HairDyeFeature.cs` 仍需从 Level44 复制并改命名空间；倾倒角度、料流粒子/`hairDyeArea` 位置尺寸与 `hairDyeColor` 需按美术复核）。
- **物品白名单与细长物容器**：几何/既有物品覆盖（`PlacementFilterFeature`/`PlacementTargetFilter`/`LongItemPlacement` 已自动配置，但接收 collider 的杯口位置与 `size` 开口需按美术调；房间既有旧物品需补齐 `PlacementFilterFeature`，否则拖到白名单接收方不会被拦截）。
- **浮沉（PRD「浮沉」= `水面`/`水中`/`沉底`）**：`EnsureFlotation` 已自动在根节点挂 `DragToolFlotage` 并写入 `density`（`0.5`/`0.8`/`2`）与 `dragInWater`（`specialRule` 含 `特殊_脱离水域` 时 `false`，其余 `true`，无需人工处理）；需确认房间存在 `WaterRegion` 水域节点（否则组件运行期不生效）。
- **`collider` 的几何与数量**：生成器已建默认 `collider_1` 台面或物品 `collider` 容器，需按美术调整位置/尺寸并按需补 `collider_2..N`、`size` 子节点。
- **`trashroom`/`toiletroom` 的开合变体**：`FrameOpenCloseFeature` + `TrashCanFeature`、帧图与按钮位置（仅 PRD 明确要求开盖时）。
- **柜门/抽屉开合的帧图与尺寸位置**：节点和组件已由 `EnsureCabinetOpenClose` 建好：`frames` 下 2 帧是 `icon` 占位图，所有节点统一 `100×100` 占位尺寸；需替换帧图并重新排布。
- **可饮用物品的液体美术与判定区几何**：`drink`/`receiveWater` 已按占位比例建好、`DrinkFeature`/`WaterCupFeature` 已挂并回填字段，但 `water` 图形、`drink`/`receiveWater` 贴合位置要按美术调；杯子缺 `water` 时接水不可见。
- **喝完后按角色播放表情的 `DrinkFeature.afterDrinkFaces`**：PRD 宠物/角色交互说明写“播放完【吃喝】后立马播放【emo】”等时，在对应物品的 `DrinkFeature.afterDrinkFaces` 手动添加角色 + 表情索引；生成器不自动填。
- **手持一次性动作 Feature 的房间副本**：生成器只挂已存在的 `DumbbellWorkoutFeature`，缺文件时需从 Level44 复制并改命名空间。
- **挂钟按当前时间显示（`clock`）**：`EnsureClock` 已自动补 `icon/hour`、`icon/minute` 两个 Image 指针节点（`raycastTarget=0`，pivot/表盘圆心/朝向补偿读取 plan 的 `clockDialOffset`/`clockHourPivot`/`clockMinutePivot`/`clockHourAngleOffset`/`clockMinuteAngleOffset`）并挂本房间 `RoomClockFeature`；仍需人工确认几何字段已按贴图实测填写（缺 `{编号}_1.png`/`{编号}_2.png` 会告警占位）、本房间 `RoomClockFeature.cs` 副本存在（否则生成器告警跳过挂载），侧栏预览固定 12 点，参考 44_143。
- **正面床被子开合 + 睡眠/清醒切换（`bed-sleep`）**：`EnsureBedSleep` 已按 plan 的 `bedSleepers`/`bedPets`/`bedOpenOffset`/`bedClosedOffset` 自动补根节点直接子节点 `sleeproom`/`sleeproom_N`（Layer 5、`BoxCollider2D`、`SleepRoomProfile`、`RectMask2D`）、`petsleeproom`（Layer 5、`trigger`、`PetSleepRoomProfile`）、被子掀开/盖好外观 `icon_1`/`icon_2`（`{编号}_2.png` 掀开 / `{编号}_1.png` 盖好）与透明按钮 `openBtn`，并挂本房间 `SleepToggleFeature` 回填 `toggleButton`/`openVisual`/`closedVisual`/`sleepRooms`、`statusIndex=2`（**禁止用 `statuses[0]`**）；仍需人工复核比例占位的睡眠区/被子/按钮位置尺寸、补齐缺图告警项、准备本房间 `SleepToggleFeature.cs` 副本（否则生成器告警跳过挂载）；宠物与 `petsleeproom` 也参与切换（`bedPets=false` 可关闭），参考 44_106。
- **手持自动打开的 `icon_1`/`icon_2` 尺寸位置与房间 Feature 副本**：`{编号}_1.png` 缺失时用 `icon` 占位；生成器只挂已存在的本房间 `HandPaperVisualFeature`。
- **通用物品开合（`item-open-close`）**：`EnsureItemOpenClose` 已补 `btn1`/`close`/`open` 并挂本房间 `OpenCloseFeature`（及按需 `OpenCloseResizeFeature`）；缺展开态贴图 `{编号}_1.png` 会告警占位；缺失本房间 `OpenCloseFeature.cs`/`OpenCloseResizeFeature.cs` 时需从 `Level46`（或 `Level44`/`Level35`）复制并改命名空间；多色变体需人工复制配对。
- **雨伞（`umbrella`）**：`EnsureUmbrella` 已补 `btn1`/`close`/`open`（`-90°`）、`LongItemFeature`、`HandHoldInfoFeature` 及本房间 `OpenCloseFeature`/`UmbrellaFeature`；仍需人工微调握柄 `BoxCollider2D` 偏移与尺寸、在 `btn1/open` 下补透明点击热区、按需拆分多色变体并配置 `umbrellaOpenArtName`、以及按需补充挂钩（`hookup_`）悬挂逻辑；缺失本房间 `UmbrellaFeature.cs` 时优先从 `Level46` 复制并改命名空间。
- **屏幕切换的 `screens` 位置与 `btn1` 范围**：按 `icon` 居中占位；本房间缺 `ScreenCycleFeature` 时需补齐副本。
- **单击拆袋/生成物品的 `btn1` 范围、粒子与生成位置、产出预制件存在性**：`EnsureClickUnwrap`/`EnsureClickSpawn` 已自动补组件，产出 id 为空时会告警提示先询问用户；产出预制件必须存在。
- **「通用_素材变化02」的落点自动折叠/堆叠与拖动限制**：`EnsureDragVisual` 已自动挂 `DragVisualFeature`，但按落点切换展开/折叠、堆叠区和被堆叠锁定仍需人工补房间 Feature（参考 `YogaMatFeature`）。
- **「通用_素材变化01/02」缺 A/B 贴图或本房间 `DragVisualFeature` 副本时的告警项**。
- **物品灯具的 `open`/`flame`/燃烧熄灭粒子位置尺寸**：图已按 `{编号}_k.png` 自动替换、粒子已自动挂接，但 `anchoredPosition` 为占位值需按美术微调。
- **家具灯的 `open` 亮灯图位置**：`EnsureLamp` 已按 `lightArtName`（为空回退 `{编号}_1`）写入亮灯图并把 `open` 的 `sizeDelta` 设为亮灯图贴图尺寸，但 `anchoredPosition` 为居中占位，需按美术微调（如 46_1022 吊灯亮灯图小于熄灯图）。
- **大箱 `FurnitureBoxFeature.initiallyLitFurnitureIds` 的核对**：生成器 `UpdateBigBoxInitiallyLitFurniture` 已按 plan 的 `initiallyLitAfterUnbox` 自动写入并清理残留的别房间 ID；若使用旧 plan 未填该字段，需改用新 plan 或在 plan 行补 `initiallyLitAfterUnbox: true` 后重跑生成器。
- **拖拽粒子子节点的位置/缩放/层级与 `DragEffectFeature` 房间副本**：生成器只挂已存在的本房间 `DragEffectFeature`，粒子按公共预制体默认尺寸居中实例化。
- **容器上的 `LongItemPlacement`** 与几何按美术检查。
- **物品音响（`通用_音响`）**：本房间 `AudioItemFeature.cs` 副本、BGM 实际音轨名与 `itemdata.json` 初始摆放（结构/组件已由 `EnsureAudio` 自动补齐，音轨名先按 `room{N}_1..N` 占位，粒子/指示灯位置需美术微调）。
- **除 `LightFeature`/`DrinkFeature` 等自动挂载外的 Feature**：本房间副本是否齐全、特殊命名节点是否存在。
- **Feature 音效回写核对**：PRD 音效列或交互说明写了音效，但当前生成器对该 Feature 的音效字段仍使用硬编码默认值（如 `handOpenSound`、`openSound`/`closeSound`、`switchSound`、`loopSound`、`flushSound`、`turnOnSoundPrefix`/`turnOffSoundPrefix` 等）或尚未自动生成该 Feature 时，生成后需主动回写预制件对应序列化字段；若项目暂无对应音频文件，需在交付说明中列出缺失音名。
- **食物配色**：`FoodComponent` 的 `primaryColor`/`secondColor`/`packPrimaryColor`/`packSecondColor` 默认白色；允许读取食物贴图取颜色面积最宽的颜色配置（必要时按美术微调）。
- **食物切开 / 刀具（`kitchen-knife`）**：当前生成器不自动生成刀具与食物切片结构；刀具端需确保本房间存在 `KitchenKnifeFeature.cs` 副本并挂在物品根节点（可选配置 `blade` 刀刃区域 `RectTransform`）；被切食物端需在完整形态预制件内补齐 `RawPiece`/`CookedPiece` 子节点（复用切开形态贴图，不动态生成独立切片预制件）。
- **灶台/烤箱烹饪（`stove`）**：当前生成器不自动生成灶台/烤箱结构；需确保本房间有 `StoveFeature.cs` 副本、`DragItem{N}.CheckIsCooking()` 与 `ClickEvent{N}.IsSkipEvent()` 放行，在家具预制件上手动绑定 `ovenDoor`/`ovenStorage`/`hobSurface`/`burnerButton`/`flames`/`burnerKnobs`/`ovenAudio` 并核对 `statusIndex`（避开柜门等已占存档位）；若本房间有 `DrinkFeature`，可参考 Level43 补充饮品加热联动。
- **电梯门与跨层乘梯（`elevator`）**：当前生成器不自动生成电梯结构（PRD 若拆为「电梯门 + 电梯按钮」两行，按钮合并做在电梯预制件 `floorButtons` 子节点内）；需复制本房间 `ElevatorFeature.cs` 与 `ElevatorRoomFeature.cs` 副本，按 `35_3062` 搭建 `mask/floor`（Layer 7，常驻启用）、`doorButton`（自身 `Image.raycastTarget=0`，左右 `Filled` 门扇 + `leftEdge`/`rightEdge` 侧边关门条 + Layer 7 `blockmask`）、`DoorField`（`openRect=icon`、`closeRect=doorButton`）及 `floorButtons`；在每层场景 `GameUI` 上挂载 `ElevatorRoomFeature`（配置同一套 `defaultElevators` 与本层 `floorButtonPanelOffset`）并同步 `Level{N}_furnituredata.json`；在 `NewUIController{N}` 接入 `MoveLiftItem` 转发与 `HandleLiftArrival` 到站对齐/开门/延后开箱引导逻辑。
- **贴图缺失**：`{编号}.png` 或其他 `{编号}_k.png` 缺失时需人工补美术。
- **入箱/初始摆放**：`furnituredata.json`（固定家具）、箱体 `pos` 节点数量与排布、`itemdata.json`（开箱前默认摆放）按 `references/base/generator.md` 人工执行/核对。
