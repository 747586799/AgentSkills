# 生成后仍需人工补齐清单（脚本不会猜）

每命中对应关键词卡时，把对应人工项写入交付说明；不要因为生成器已自动补结构就认为完成。

- **通用_染发**：本房间 `HairDyeFeature.cs` 源码副本与美术复核（结构已由 `EnsureHairDye` 自动补齐，但 `HairDyeFeature.cs` 仍需从 Level44 复制并改命名空间；倾倒角度、料流粒子/`hairDyeArea` 位置尺寸与 `hairDyeColor` 需按美术复核）。
- **物品白名单与细长物容器**：几何/既有物品覆盖（`PlacementFilterFeature`/`PlacementTargetFilter`/`LongItemPlacement` 已自动配置，但接收 collider 的杯口位置与 `size` 开口需按美术调；房间既有旧物品需补齐 `PlacementFilterFeature`，否则拖到白名单接收方不会被拦截）。
- **`collider` 的几何与数量**：生成器已建默认 `collider_1` 台面或物品 `collider` 容器，需按美术调整位置/尺寸并按需补 `collider_2..N`、`size` 子节点。
- **`trashroom`/`toiletroom` 的开合变体**：`FrameOpenCloseFeature` + `TrashCanFeature`、帧图与按钮位置（仅 PRD 明确要求开盖时）。
- **柜门/抽屉开合的帧图与尺寸位置**：节点和组件已由 `EnsureCabinetOpenClose` 建好：`frames` 下 2 帧是 `icon` 占位图，所有节点统一 `100×100` 占位尺寸；需替换帧图并重新排布。
- **可饮用物品的液体美术与判定区几何**：`drink`/`receiveWater` 已按占位比例建好、`DrinkFeature`/`WaterCupFeature` 已挂并回填字段，但 `water` 图形、`drink`/`receiveWater` 贴合位置要按美术调；杯子缺 `water` 时接水不可见。
- **喝完后按角色播放表情的 `DrinkFeature.afterDrinkFaces`**：PRD 宠物/角色交互说明写“播放完【吃喝】后立马播放【emo】”等时，在对应物品的 `DrinkFeature.afterDrinkFaces` 手动添加角色 + 表情索引；生成器不自动填。
- **手持一次性动作 Feature 的房间副本**：生成器只挂已存在的 `DumbbellWorkoutFeature`，缺文件时需从 Level44 复制并改命名空间。
- **挂钟按当前时间显示（`clock`）**：生成器暂不自动装配；需人工在 `icon` 下补 `hour`/`minute` 两个 Image 指针节点（`raycastTarget=0`，pivot 对齐指针红色轴心，`anchoredPosition` 对齐表盘圆心），从 Level44 复制 `RoomClockFeature.cs` 到本房间 `Script/Features` 并改命名空间，回填 `hourHand`/`minuteHand`/`hourAngleOffset`/`minuteAngleOffset`（贴图朝上填 0、朝右填 90）；侧栏预览需固定 12 点，参考 44_143。
- **正面床被子开合 + 睡眠/清醒切换（`bed-sleep`）**：生成器暂不自动装配；需人工补根节点直接子节点 `sleeproom`/`sleeproom_N`（Layer 5、`BoxCollider2D`、`SleepRoomProfile`）、被子掀开/盖好两套外观与透明点击按钮，从 Level44 复制 `SleepToggleFeature.cs` 到本房间并改命名空间，回填 `toggleButton`/`openVisual`/`closedVisual`/`sleepRooms` 且 `statusIndex=2`（**禁止用 `statuses[0]`**，公共落位逻辑把它当“不可睡”）；宠物与 `petsleeproom` 不参与，参考 44_106。
- **手持自动打开的 `icon_1`/`icon_2` 尺寸位置与房间 Feature 副本**：`{编号}_1.png` 缺失时用 `icon` 占位；生成器只挂已存在的本房间 `HandPaperVisualFeature`。
- **屏幕切换的 `screens` 位置与 `btn1` 范围**：按 `icon` 居中占位；本房间缺 `ScreenCycleFeature` 时需补齐副本。
- **单击拆袋/生成物品的 `btn1` 范围、粒子与生成位置、产出预制件存在性**：`EnsureClickUnwrap`/`EnsureClickSpawn` 已自动补组件，产出 id 为空时会告警提示先询问用户；产出预制件必须存在。
- **「通用_素材变化02」的落点自动折叠/堆叠与拖动限制**：`EnsureDragVisual` 已自动挂 `DragVisualFeature`，但按落点切换展开/折叠、堆叠区和被堆叠锁定仍需人工补房间 Feature（参考 `YogaMatFeature`）。
- **「通用_素材变化01/02」缺 A/B 贴图或本房间 `DragVisualFeature` 副本时的告警项**。
- **物品灯具的 `open`/`flame`/燃烧熄灭粒子位置尺寸**：图已按 `{编号}_k.png` 自动替换、粒子已自动挂接，但 `anchoredPosition` 为占位值需按美术微调。
- **大箱 `FurnitureBoxFeature.initiallyLitFurnitureIds` 的核对**：生成器 `UpdateBigBoxInitiallyLitFurniture` 已按 plan 的 `initiallyLitAfterUnbox` 自动写入并清理残留的别房间 ID；若使用旧 plan 未填该字段，需改用新 plan 或在 plan 行补 `initiallyLitAfterUnbox: true` 后重跑生成器。
- **拖拽粒子子节点的位置/缩放/层级与 `DragEffectFeature` 房间副本**：生成器只挂已存在的本房间 `DragEffectFeature`，粒子按公共预制体默认尺寸居中实例化。
- **容器上的 `LongItemPlacement`** 与几何按美术检查。
- **物品音响（`通用_音响`）**：本房间 `AudioItemFeature.cs` 副本、BGM 实际音轨名与 `itemdata.json` 初始摆放（结构/组件已由 `EnsureAudio` 自动补齐，音轨名先按 `room{N}_1..N` 占位，粒子/指示灯位置需美术微调）。
- **除 `LightFeature`/`DrinkFeature` 等自动挂载外的 Feature**：本房间副本是否齐全、特殊命名节点是否存在。
- **食物配色**：`FoodComponent` 的 `primaryColor`/`secondColor`/`packPrimaryColor`/`packSecondColor` 默认白色，需按食物贴图人工配色。
- **贴图缺失**：`{编号}.png` 或其他 `{编号}_k.png` 缺失时需人工补美术。
- **入箱/初始摆放**：`furnituredata.json`（固定家具）、箱体 `pos` 节点数量与排布、`itemdata.json`（开箱前默认摆放）按 `references/base/generator.md` 人工执行/核对。
